import os
import requests

# FastAPI Backend URL
BASE_URL = "http://localhost:8000/api/v1"

def test_health_and_records():
    print("1. Testing GET /api/v1/records...")
    try:
        response = requests.get(f"{BASE_URL}/records")
        print(f"Status Code: {response.status_code}")
        print(f"Existing Records Count: {len(response.json())}")
    except Exception as e:
        print(f"Connection Error: Is your FastAPI server running? Details: {e}")
        return

def test_document_upload():
    print("\n2. Testing POST /api/v1/ingest/upload (AI Pipeline)...")
    
    # Create a dummy test file if it doesn't exist
    dummy_filename = "test_sample_712.pdf"
    if not os.path.exists(dummy_filename):
        with open(dummy_filename, "wb") as f:
            f.write(b"%PDF-1.4 Mock Land Record Binary Stream for Testing AI Pipeline")

    url = f"{BASE_URL}/ingest/upload"
    
    # Multipart form-data payload matching your FastAPI endpoint
    files = {
        "file": (dummy_filename, open(dummy_filename, "rb"), "application/pdf")
    }
    data = {
        "language": "Marathi",
        "document_type": "register_7_12",
        "state": "Maharashtra",
        "district": "Pune",
        "enable_denoise": True,
        "enable_cadastral_vector": True,
        "enable_dilrmp_check": True
    }

    try:
        response = requests.post(url, files=files, data=data)
        print(f"Upload Status Code: {response.status_code}")
        result = response.json()
        print("Upload Response JSON:")
        print(result)

        # Verify recordId was returned so frontend router can navigate
        record_id = result.get("recordId")
        if record_id:
            print(f"\n3. Testing GET /api/v1/records/{record_id} (Verification Payload)...")
            record_res = requests.get(f"{BASE_URL}/records/{record_id}")
            print(f"Record Fetch Status Code: {record_res.status_code}")
            record_data = record_res.json()
            print(f"Extracted Fields Count: {len(record_data.get('fields', []))}")
            print(f"Overall Confidence Score: {record_data.get('confidenceScore')}%")
            print("AI Pipeline Integration Test PASSED Successfully! 🎉")
        else:
            print("Error: recordId was not returned in the upload response.")

    except Exception as e:
        print(f"Upload test failed: {e}")
    finally:
        # Cleanup test dummy file
        if os.path.exists(dummy_filename):
            os.remove(dummy_filename)

if __name__ == "__main__":
    print("--- Starting FastAPI Backend Integration Tests ---")
    test_health_and_records()
    test_document_upload()