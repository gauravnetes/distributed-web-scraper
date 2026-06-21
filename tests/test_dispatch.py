import httpx 
import time 
import sys 

API_URL = "http://localhost:8000/api/v1/scrape"

payload = {
    "target_domain": "mixed-testing", 
    "urls": [
        "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", 
        "https://quotes.toscrape.com/js/", 
        "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html"
    ]
}

def run_simulation(): 
    print("Dispatching Batch Job to Control Plane...") 
    
    with httpx.Client(timeout=10.0) as client: 
        try: 
            res = client.post(f"{API_URL}/dispatch", json=payload) 
            res.raise_for_status() 
        except Exception as e: 
            print(f"API Connection Failed. Is FastAPI running? Error: {e}")
            sys.exit(1) 
            
        res_data = res.json() 
        job_id = res_data.get("job_id") 
        
        print(f"Job Accepted! UUID: {job_id}") 
        print("Polling Postgres Status Ledger...\n") 
        
        while True: 
            status_res = client.get(f"{API_URL}/status/{job_id}") 
            status_data = status_res.json() 
            
            completed = status_data['completed_urls'] 
            failed = status_data['failed_urls'] 
            total = status_data['total_urls'] 
            
            print(f"[{status_data['status']}] -> Success: {completed} | Failed: {failed} | Total: {total}")
            
            if status_data['status'] == "COMPLETED": 
                print("\n Entire Distributed Batch Processed!") 
                break 
            
            time.sleep(1.5)
            
if __name__ == "__main__": 
    run_simulation()  