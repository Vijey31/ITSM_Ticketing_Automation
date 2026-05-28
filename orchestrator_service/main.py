import asyncio
import os
from dotenv import load_dotenv, find_dotenv
from contextlib import asynccontextmanager

# 1. BULLETPROOF ENV LOADER: Finds the .env file in the parent directory and loads it
load_dotenv(find_dotenv())

from fastapi import FastAPI
import uvicorn
from core.graph import build_graph
from core.state import ITSMState
from tools.servicenow import fetch_new_incidents, update_incident_state

graph = build_graph()

async def process_ticket(ticket: dict):
    # ENTERPRISE FIX: Clean the ServiceNow reference field dynamically
    raw_caller = ticket.get("caller_id", "")
    clean_user_id = raw_caller.get("value", "") if isinstance(raw_caller, dict) else raw_caller

    state = ITSMState(
        ticket_id=ticket.get("sys_id", "UNKNOWN"),
        short_description=ticket.get("short_description", ""),
        user_id=clean_user_id,  # Now passing the clean ID, no matter who submits the ticket
        extracted_intent=None,
        infrastructure_context=None,
        managed_device=False,
        decision_routing=None,
        execution_logs=[],
        resolution_status=None
    )
    
    print(f"Processing ticket {state['ticket_id']}...")
    final_state = await graph.ainvoke(state)
    
    snow_state_map = {
        "Closed": "3",
        "Resolved": "6",
        "Escalated": "2",
        "Failed": "2"
    }
    target_state = snow_state_map.get(final_state.get("resolution_status", "Failed"), "2")
    
    work_notes = "\n".join(final_state.get("execution_logs", []))
    comments = ""
    
    for log in final_state.get("execution_logs", []):
        if log.startswith("STEPS_GENERATED:"):
            comments = log.replace("STEPS_GENERATED:", "").strip()
            break
            
    if not comments and final_state.get("resolution_status") == "Closed":
        comments = "Your issue has been automatically resolved by our AI agent."
        
    if comments:
        work_notes += f"\n\nUser Comments:\n{comments}"
        
    await update_incident_state(final_state["ticket_id"], target_state, work_notes)
    print(f"Ticket {state['ticket_id']} processing complete.")

async def polling_loop():
    while True:
        try:
            print("Polling ServiceNow for new incidents...")
            incidents = await fetch_new_incidents()
            for incident in incidents:
                await process_ticket(incident)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error in polling loop: {e}")
            
        await asyncio.sleep(15)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(polling_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(title="ITSM Orchestrator Service", lifespan=lifespan)

@app.get("/health")
def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
