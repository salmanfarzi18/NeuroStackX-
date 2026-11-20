import os
import sys

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_ai_assistant():
    print("Testing AI Assistant Endpoints...")
    client = TestClient(app)
    
    # Login
    login_data = {"username": "admin@warehouse.com", "password": "AdminPass123"}
    resp = client.post("/api/auth/login-form", data=login_data)
    print(f"Login Status Code: {resp.status_code}")
    print(f"Login Response: {resp.json()}")
    if resp.status_code != 200 or "access_token" not in resp.json():
        raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    failed = False
    
    # Explain Decision
    resp = client.get("/api/ai/explain-decision/1", headers=headers)
    if resp.status_code == 200:
        data = resp.json()
        print(f"[OK] Explain Decision returned 200")
    elif resp.status_code == 404:
        print("[WARN] Explain Decision returned 404 (Decision 1 not found), this is acceptable in tests if no decisions exist.")
    else:
        print(f"[FAIL] Explain Decision failed: {resp.status_code} {resp.text}")
        failed = True
        
    # Explain Procurement
    resp = client.get("/api/ai/explain-procurement/1", headers=headers)
    if resp.status_code == 200:
        print(f"[OK] Explain Procurement returned 200")
    elif resp.status_code == 404:
        print("[WARN] Explain Procurement returned 404 (Plan 1 not found)")
    else:
        print(f"[FAIL] Explain Procurement failed: {resp.status_code} {resp.text}")
        failed = True
        
    # Explain Agent
    resp = client.get("/api/ai/explain-agent/inventory_agent", headers=headers)
    if resp.status_code == 200:
        print(f"[OK] Explain Agent returned 200")
    elif resp.status_code == 404:
        print("[WARN] Explain Agent returned 404")
    else:
        print(f"[FAIL] Explain Agent failed: {resp.status_code} {resp.text}")
        failed = True
        
    # Executive Summary
    resp = client.get("/api/ai/executive-summary", headers=headers)
    if resp.status_code == 200:
        print(f"[OK] Executive Summary returned 200")
    else:
        print(f"[FAIL] Executive Summary failed: {resp.status_code} {resp.text}")
        failed = True

    return not failed

if __name__ == "__main__":
    if test_ai_assistant():
        sys.exit(0)
    else:
        sys.exit(1)
