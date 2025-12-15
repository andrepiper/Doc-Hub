import requests
import json

BASE_URL = "http://127.0.0.1:8000/api/v1/agent/converse/"

def test_clear_focus():
    print("Testing 'clear focus'...")
    try:
        response = requests.post(BASE_URL, json={"text": "clear focus"})
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

def test_global_search():
    print("\nTesting global search with a generic query...")
    try:
        # We assume there might be documents, but even if empty, it should return a specific message
        response = requests.post(BASE_URL, json={"text": "What are the main topics?"})
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Focused Document: {data.get('focused_document_id')}")
        print(f"Response Text: {data.get('response_text')}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_clear_focus()
    test_global_search()
