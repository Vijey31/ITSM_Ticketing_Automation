import json
import httpx
from langgraph.graph import StateGraph, END
from core.state import ITSMState

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3"

async def ollama_generate(prompt: str) -> str:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(OLLAMA_URL, json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            }, timeout=300.0)
            response.raise_for_status()
            return response.json().get("response", "")
        except Exception as e:
            print(f"Ollama generation error: {e}")
            return ""

async def triage_agent(state: ITSMState):
    """Parses short_description via Ollama to output intent JSON."""
    prompt = f"Analyze this IT ticket description and output ONLY a JSON object with a single key 'intent' (e.g., 'password_unlock', 'software_install', 'hardware_issue'). Ticket: {state['short_description']}"
    response = await ollama_generate(prompt)
    
    intent = "unknown"
    try:
        start_idx = response.find("{")
        end_idx = response.rfind("}") + 1
        if start_idx != -1 and end_idx != -1:
            intent_data = json.loads(response[start_idx:end_idx])
            intent = intent_data.get("intent", "unknown")
    except Exception:
        pass
        
    state["extracted_intent"] = intent
    state["execution_logs"].append(f"Triage: Extracted intent '{intent}'")
    return state

async def research_agent(state: ITSMState):
    """Uses httpx to query Port 8001 to enrich the ticket with the user's AD state and device management status."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"http://localhost:8001/api/v1/identity/status/{state['user_id']}")
            if response.status_code == 200:
                data = response.json()
                state["infrastructure_context"] = data
                
                # BUG FIXED: Using the correct dictionary key from Port 8001
                state["managed_device"] = data.get("managed_device", False) 
                
                state["execution_logs"].append(f"Research: Fetched context for user {state['user_id']}. Managed: {state['managed_device']}")
            else:
                state["infrastructure_context"] = {}
                state["managed_device"] = False
                state["execution_logs"].append(f"Research: Failed to fetch context for user {state['user_id']}")
        except Exception as e:
            state["infrastructure_context"] = {}
            state["managed_device"] = False
            state["execution_logs"].append(f"Research: Error fetching context - {e}")
    return state

def critic_agent(state: ITSMState):
    """Evaluates policy constraints and routes smartly based on infrastructure context."""
    intent = state.get("extracted_intent", "").lower()
    is_managed = state.get("managed_device", False)
    
    # PROPER AGENTIC ROUTING
    if intent in ["password_unlock", "password_reset"]:
        if is_managed:
            state["decision_routing"] = "EXECUTE_ACTION"
            state["execution_logs"].append("Critic: Intent is unlock AND device is managed. Route: EXECUTE_ACTION")
        else:
            state["decision_routing"] = "PROVIDE_STEPS"
            state["execution_logs"].append("Critic: Intent is unlock BUT device is unmanaged. Route: PROVIDE_STEPS")
    else:
        state["decision_routing"] = "ESCALATE_HUMAN"
        state["execution_logs"].append("Critic: Unknown intent. Route: ESCALATE_HUMAN")
        
    return state

async def execute_action(state: ITSMState):
    """Execution Node for autonomous backend API resolution."""
    user_id = state.get("user_id")
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"http://localhost:8001/api/v1/identity/unlock/{user_id}")
            resp.raise_for_status()
            
        success_msg = "STEPS_GENERATED: Account successfully verified and unlocked in Active Directory via automated backend execution."
        state["execution_logs"].append(success_msg)
        state["resolution_status"] = "Resolved"
    except Exception as e:
        state["execution_logs"].append(f"STEPS_GENERATED: Backend execution failed: {str(e)}")
        state["resolution_status"] = "Failed"
        
    return state

async def provide_steps(state: ITSMState):
    """Execution Node for providing LLM-generated steps for unmanaged devices."""
    context = state.get("infrastructure_context", {})
    os_type = context.get("device_type", "Unknown OS")
    prompt = f"Provide a dynamic, markdown-formatted, step-by-step diagnostic guide for a user who needs to unlock their account on an unmanaged {os_type} device. Ticket description: {state['short_description']}"
    steps = await ollama_generate(prompt)
    state["execution_logs"].append(f"Execution: Generated steps for unmanaged {os_type} device.")
    state["execution_logs"].append(f"STEPS_GENERATED:{steps}")
    state["resolution_status"] = "Resolved"
    return state

async def escalate_human(state: ITSMState):
    """Execution Node for escalating to a human."""
    state["execution_logs"].append("Execution: Escalated to human agent.")
    state["resolution_status"] = "Escalated"
    return state

def route_decision(state: ITSMState):
    """Conditional router based on Critic's decision."""
    return state.get("decision_routing", "ESCALATE_HUMAN")

def build_graph():
    workflow = StateGraph(ITSMState)
    
    workflow.add_node("triage", triage_agent)
    workflow.add_node("research", research_agent)
    workflow.add_node("critic", critic_agent)
    workflow.add_node("EXECUTE_ACTION", execute_action)
    workflow.add_node("PROVIDE_STEPS", provide_steps)
    workflow.add_node("ESCALATE_HUMAN", escalate_human)
    
    workflow.set_entry_point("triage")
    workflow.add_edge("triage", "research")
    workflow.add_edge("research", "critic")
    
    workflow.add_conditional_edges(
        "critic",
        route_decision,
        {
            "EXECUTE_ACTION": "EXECUTE_ACTION",
            "PROVIDE_STEPS": "PROVIDE_STEPS",
            "ESCALATE_HUMAN": "ESCALATE_HUMAN"
        }
    )
    
    workflow.add_edge("EXECUTE_ACTION", END)
    workflow.add_edge("PROVIDE_STEPS", END)
    workflow.add_edge("ESCALATE_HUMAN", END)
    
    return workflow.compile()