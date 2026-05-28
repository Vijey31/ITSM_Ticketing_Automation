from fastapi import FastAPI
import logging

app = FastAPI(title="Dynamic EY Corporate Infrastructure")
logger = logging.getLogger("infra_service")

# Dynamic state store to hold accounts we interact with
ACTIVE_DIRECTORY = {}

@app.get("/api/v1/identity/status/{user_id}")
async def get_user_status(user_id: str):
    """Dynamically mocks an Active Directory lookup for ANY user."""
    # Reject dirty data (if the orchestrator fails to clean it)
    if "http" in user_id or "{" in user_id:
        return {"status": "NOT_FOUND", "managed_device": False, "error": "Invalid ID format"}
        
    # If we haven't seen this user before, dynamically create them as LOCKED
    if user_id not in ACTIVE_DIRECTORY:
        ACTIVE_DIRECTORY[user_id] = {
            "status": "LOCKED", 
            "managed_device": True, 
            "device_type": "MacBook Air" # <--- The AI needs this exact string to trust the environment
        }
    
    return ACTIVE_DIRECTORY[user_id]

@app.post("/api/v1/identity/unlock/{user_id}")
async def unlock_account(user_id: str):
    """Executes the unlock and updates the dynamic state."""
    if user_id in ACTIVE_DIRECTORY:
        ACTIVE_DIRECTORY[user_id]["status"] = "ACTIVE"
        logger.info(f"Successfully executed backend unlock for: {user_id}")
        return {"success": True, "message": f"Account {user_id} unlocked successfully."}
    
    return {"success": False, "message": "User not found in AD."}