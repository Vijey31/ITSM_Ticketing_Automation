from typing import TypedDict, List, Optional, Dict, Any

class ITSMState(TypedDict):
    ticket_id: str
    short_description: str
    user_id: str
    extracted_intent: Optional[str]
    infrastructure_context: Optional[Dict[str, Any]]
    managed_device: bool
    decision_routing: Optional[str]
    execution_logs: List[str]
    resolution_status: Optional[str]
