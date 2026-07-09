import json
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def run_tests():
    print("=" * 50)
    print("Starting Autonomous Agent Tests")
    print("=" * 50)
    
    # Test 1: Standard Business Request
    print("\n--- Test 1: Standard Business Request ---")
    standard_req = "Write a standard meeting minutes document for a Q3 planning meeting. It should have attendees, key discussion points on budget and hiring, and action items."
    print(f"Request: {standard_req}")
    
    response1 = client.post("/agent", json={"request": standard_req})
    if response1.status_code == 200:
        data1 = response1.json()
        print(f"\nMessage: {data1.get('message')}")
        print(f"Generated Document Path: {data1.get('document_path')}")
        print(f"Execution Plan: {json.dumps(data1.get('execution_plan'), indent=2)}")
    else:
        print(f"Failed: {response1.text}")
        
    print("\n" + "=" * 50)
    
    # Test 2: Complex Request
    print("\n--- Test 2: Complex Request ---")
    complex_req = "We need a strategy document to launch our new 'CloudSync' product, but I'm not sure what the target audience should be or the pricing model. Can you decide on reasonable assumptions for a SaaS product, outline the marketing plan, define the audience, and give me a 3-month rollout roadmap?"
    print(f"Request: {complex_req}")
    
    response2 = client.post("/agent", json={"request": complex_req})
    if response2.status_code == 200:
        data2 = response2.json()
        print(f"\nMessage: {data2.get('message')}")
        print(f"Generated Document Path: {data2.get('document_path')}")
        print(f"Execution Plan: {json.dumps(data2.get('execution_plan'), indent=2)}")
    else:
        print(f"Failed: {response2.text}")

if __name__ == "__main__":
    run_tests()
