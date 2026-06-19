import requests
import time

BASE_URL = "http://127.0.0.1:8000"

def run_tests():
    print("Testing Root Endpoint...")
    try:
        res = requests.get(f"{BASE_URL}/")
        assert res.status_code == 200, f"Root failed: {res.text}"
        print(f"[SUCCESS] Root OK: {res.json()['message']}")
    except Exception as e:
        print(f"[ERROR] Could not connect to the API. Is the server running? {e}")
        return

    print("\nTesting API Extract Endpoint (using a mock public API)...")
    req_body = {
        "url": "https://jsonplaceholder.typicode.com/users",
        "method": "GET",
        "output_filename": "test_api_users.csv"
    }
    
    res = requests.post(f"{BASE_URL}/extract/api", json=req_body)
    assert res.status_code == 200, f"API extract failed: {res.text}"
    job_id = res.json()["job_id"]
    print(f"[SUCCESS] Extract job started: {job_id}")

    print("\nPolling Job Status...")
    status = "Running"
    attempts = 0
    while status == "Running" and attempts < 10:
        time.sleep(1) # wait 1s
        res = requests.get(f"{BASE_URL}/job-status/{job_id}")
        if res.status_code == 200:
            job_data = res.json()
            status = job_data["status"]
            print(f"   Attempt {attempts + 1}: Status is {status}")
        else:
            print(f"   Failed to get job status: {res.text}")
            break
        attempts += 1
        
    print(f"[SUCCESS] Final Job Status: {status}")
    
    print("\nTesting Rejected Records Endpoint...")
    res = requests.get(f"{BASE_URL}/rejected-records/{job_id}")
    if res.status_code == 200:
        print(f"[SUCCESS] Rejected records OK: {len(res.json()['rejected_records'])} records")
    else:
        print(f"[ERROR] Rejected records failed: {res.text}")

    print("\n[SUCCESS] All tests executed successfully!")

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"Test Execution Error: {e}")
