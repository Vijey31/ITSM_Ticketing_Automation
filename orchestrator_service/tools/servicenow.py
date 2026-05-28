import os
import httpx
import logging
import base64

# Configure structured logging
logger = logging.getLogger("servicenow_integration")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

SERVICENOW_INSTANCE_URL = os.getenv("SERVICENOW_INSTANCE_URL")
SERVICENOW_USERNAME = os.getenv("SERVICENOW_USERNAME")
SERVICENOW_PASSWORD = os.getenv("SERVICENOW_PASSWORD")

def get_auth_headers() -> dict:
    if not SERVICENOW_USERNAME or not SERVICENOW_PASSWORD:
        logger.error("Missing SERVICENOW_USERNAME or SERVICENOW_PASSWORD environment variables.")
        return {}
    
    auth_str = f"{SERVICENOW_USERNAME}:{SERVICENOW_PASSWORD}"
    b64_auth_str = base64.b64encode(auth_str.encode()).decode()
    return {
        "Authorization": f"Basic {b64_auth_str}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

def get_base_url() -> str:
    if not SERVICENOW_INSTANCE_URL:
        logger.error("Missing SERVICENOW_INSTANCE_URL environment variable.")
        return ""
    
    # Strip trailing slash if present
    base_url = SERVICENOW_INSTANCE_URL.rstrip('/')
    return f"{base_url}/api/now/table/incident"

async def fetch_new_incidents() -> list:
    url = get_base_url()
    if not url:
        return []
        
    headers = get_auth_headers()
    if not headers:
        return []
        
    query_params = {
        "sysparm_query": "state=1^ORDERBYDESCsys_created_on",
        "sysparm_limit": "5"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            logger.info("Fetching new incidents from ServiceNow Table API...")
            response = await client.get(url, headers=headers, params=query_params)
            response.raise_for_status()
            
            data = response.json()
            incidents = data.get("result", [])
            logger.info(f"Successfully fetched {len(incidents)} new incidents.")
            return incidents
        except httpx.HTTPError as e:
            logger.error(f"HTTPError encountered while fetching incidents: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error while fetching incidents: {e}")
            return []

async def update_incident_state(sys_id: str, new_state: str, work_notes: str) -> dict:
    url = get_base_url()
    if not url:
        logger.error("ServiceNow base URL is missing or invalid.")
        return {}
        
    endpoint_url = f"{url}/{sys_id}"
    headers = get_auth_headers()
    if not headers:
        logger.error("ServiceNow authentication headers could not be generated.")
        return {}
        
    # Build a compliant ITIL payload for State 6 (Resolved)
    payload = {
        "state": str(new_state),
        "work_notes": work_notes if work_notes else "Incident updated by AI Orchestrator."
    }
    
    if str(new_state) == "6":
        payload["close_code"] = "Solved (Permanently)"
        payload["close_notes"] = work_notes if work_notes else "Resolved automatically by Agentic Core."
        payload["resolution_code"] = "Solved (Permanently)"
        payload["resolution_notes"] = work_notes if work_notes else "Resolved automatically by Agentic Core."

    logger.info(f"Sending PATCH request to: {endpoint_url}")
    logger.info(f"Payload configuration: {payload}")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.patch(endpoint_url, headers=headers, json=payload)
            
            print(f"\n--- SERVICENOW RESPONDED ---")
            print(f"HTTP Status Code: {response.status_code}")
            
            # Catch unauthorized or session timeout issues immediately
            if response.status_code in [401, 403]:
                logger.error(f"Authentication failure ({response.status_code}). Check your credentials in .env")
                return {}
                
            # Verify if the response is actually valid JSON before parsing
            content_type = response.headers.get("Content-Type", "")
            if "application/json" not in content_type:
                print("CRITICAL WARNING: ServiceNow returned HTML instead of JSON. The instance might be sleeping or redirected to a login page.")
                print(f"Raw Snippet: {response.text[:500]}")
                return {}

            response.raise_for_status()
            data = response.json()
            logger.info(f"Successfully updated incident {sys_id} in cloud database.")
            return data.get("result", {})
            
        except httpx.HTTPStatusError as e:
            logger.error(f"ServiceNow database rejected modification. Status: {e.response.status_code}")
            logger.error(f"Server message: {e.response.text}")
            return {}
        except Exception as e:
            logger.error(f"Internal Python Exception triggered during processing: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {}