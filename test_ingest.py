import requests

url_base = "http://127.0.0.1:8000"

# 1. Upload
files = {'file': open('test_data.csv', 'rb')}
r1 = requests.post(f"{url_base}/upload/", files=files)
print("Upload:", r1.json())
file_id = r1.json()['filename']

# 2. Detect
r2 = requests.post(f"{url_base}/detect-schema", json={"file_id": file_id})
print("Detect:", r2.json())
mappings = r2.json()['mappings']

# 3. Apply
r3 = requests.post(f"{url_base}/apply-mapping", json={"file_id": file_id, "mappings": mappings})
print("Apply:", r3.json())

# 4. Ingest
r4 = requests.post(f"{url_base}/ingest", json={"file_id": file_id})
print("Ingest:", r4.text)
