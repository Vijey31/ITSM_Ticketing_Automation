import asyncio
import os
import httpx
from dotenv import load_dotenv

# 1. Force load the .env file
load_dotenv()

SN_URL = os.getenv('SERVICENOW_INSTANCE_URL')
SN_USER = os.getenv('SERVICENOW_USERNAME')
SN_PASS = os.getenv('SERVICENOW_PASSWORD')

# 2. Sanity check: Ensure no trailing slash breaks the API route
print(f"Sanity Check - Raw URL: '{SN_URL}'")
clean_url = str(SN_URL).rstrip('/') if SN_URL else ""
print(f"Sanity Check - Cleaned URL: '{clean_url}'")

async def main():
    if not clean_url:
        print("ERROR: URL is completely missing from .env")
        return

    # The exact ServiceNow Table API endpoint
    api_endpoint = f"{clean_url}/api/now/table/incident?sysparm_query=state=1&sysparm_limit=5"
    print(f"Reaching out to: {api_endpoint}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(api_endpoint, auth=(SN_USER, SN_PASS))
            
            print(f"\n--- SERVER RESPONSE ---")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json().get('result', [])
                if not data:
                    print("Connected successfully (200 OK), but no 'New' tickets were found in the database.")
                for inc in data:
                    print(f"SUCCESS! Found Ticket: {inc.get('number')} - {inc.get('short_description')}")
            
            elif response.status_code == 401:
                print("401 Unauthorized: Your username or password in the .env file is incorrect.")
            elif response.status_code == 404:
                print("404 Not Found: The instance URL is wrong, or the developer instance has gone to sleep.")
            else:
                print(f"Failed. ServiceNow returned HTML instead of JSON. Raw output:")
                print(response.text[:500]) # Prints the first 500 characters of the error page
                
    except Exception as e:
        print(f"Critical Network Failure: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())