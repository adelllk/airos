import requests

BASE_URL = "http://127.0.0.1:8000"

print("1. Uploading file...")
try:
    with open("test_data.csv", "rb") as f:
        files = {"file": ("test_data.csv", f, "text/csv")}
        res = requests.post(f"{BASE_URL}/upload/", files=files)
        
    if res.status_code != 200:
        print("Upload failed!", res.text)
        exit(1)

    file_id = res.json()["filename"]
    print(f"Uploaded! File ID: {file_id}")

    print("\n2. Detecting schema (Wait a few seconds for Gemini)...")
    res = requests.post(f"{BASE_URL}/detect-schema", json={"file_id": file_id})

    if res.status_code == 200:
        data = res.json()
        print("\n--- MAPPING RESULTS ---")
        for mapping in data["mappings"]:
            print(f"Raw Column: '{mapping['source_column']}'")
            print(f" -> Mapped to: '{mapping['canonical_field']}'")
            print(f" -> Confidence: {mapping['confidence']}")
            print(f" -> Layer used: {mapping['layer']}")
            print("-" * 30)
    else:
        print("Detect schema failed!", res.text)
except requests.exceptions.ConnectionError:
    print("Could not connect to the API. Is the server running on port 8000?")
