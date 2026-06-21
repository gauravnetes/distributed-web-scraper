import asyncio 
import httpx 
import sys 

BASE_URL = "http://127.0.0.1:8000/api/v1" 

# target bot detection test page to test stealth plugin 
TARGET_URLS = [
    "https://bot.sannysoft.com/"
]

async def run_test(): 
    async with httpx.AsyncClient(timeout=30.0) as client: 
        print("Step I: Dispatching Batch Job to Control Plane...") 
        payload = { 
                   "urls": TARGET_URLS, 
                   "prefer_browser": True, 
                   "target_domain": "sannysoft.com"
            }
        
        try:
            dispatch_res = await client.post(f"{BASE_URL}/scrape/dispatch", json=payload)
            dispatch_res.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"❌ Server rejected payload with 422 Validation Error!")
            print(f"🔍 Validation Details: {e.response.text}")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Failed to connect to FastAPI server: {e}")
            sys.exit(1)
            
        job_data = dispatch_res.json()
        job_id = job_data.get("job_id") 
        print(f"Job Accepted! UUID: {job_id}\n") 
        
        print("Step II: Polling Postgres Status Ledger") 
        completed = False 
        while not completed: 
            status_res = await client.get(f"{BASE_URL}/scrape/status/{job_id}") 
            status_data = status_res.json() 
            
            status = status_data.get("status") 
            success_count = status_data.get("success_count", 0) 
            failed_count = status_data.get("failed_count", 0) 
            total_tasks = status_data.get("total_tasks", 0) 
            
            print(f"[{status}] -> Success: {success_count} | Failed: {failed_count} | Total: {total_tasks}") 
            
            if status in ["COMPLETED", "FAILED"]: 
                completed = True 
                break 
            await asyncio.sleep(2) 
            
        print("\n Distributed Batch Processed by ARQ Workers")
        
        print("\n📥 Step 3: Extracting Payload from MongoDB via Data Delivery API...")
        data_res = await client.get(f"{BASE_URL}/data/job/{job_id}")
        
        if data_res.status_code == 200:
            final_payload = data_res.json()
            print(f"Successfully retrieved {final_payload['returned_count']} document(s) from the Data Lake!")
            
            # check if the stealth plugin stripped the automated flags
            raw_html = final_payload["data"][0]["raw_html"]
            
            with open("sannysoft_result.html", "w", encoding="utf-8") as f:
                f.write(raw_html)
                
            print("\n🔍 Analysing Evasion Guardrails:")
            
            if "webdriver" in raw_html.lower():
                print("🔹 Webdriver flag evaluation strings found in target document storage.")
                print("Open your MongoDB viewer to see the full Sannysoft test report details!")
            else:
                print("🔹 Scrape completed successfully. Document stored without explicit blocks.")
        else:
            print(f"Failed to fetch data: {data_res.status_code} - {data_res.text}")

if __name__ == "__main__":
    asyncio.run(run_test())