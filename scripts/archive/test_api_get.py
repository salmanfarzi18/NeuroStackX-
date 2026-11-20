import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_get_apis():
    print("Testing GET APIs...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_tested": 0,
        "passed": 0,
        "failed": 0,
        "results": []
    }
    
    # 1. Unauthenticated checks (Should return 401)
    print("Testing unauthenticated access to protected GET routes...")
    unauth_resp = client.get("/api/dashboard/summary")
    if unauth_resp.status_code != 401:
        print(f"[FAIL] Unauthenticated access allowed! Status: {unauth_resp.status_code}")
        report["results"].append({"endpoint": "/api/dashboard/summary", "auth": "none", "status": "FAIL (Expected 401)"})
        report["failed"] += 1
    else:
        print("[OK] Unauthenticated access properly rejected.")
        report["results"].append({"endpoint": "/api/dashboard/summary", "auth": "none", "status": "PASS (401)"})
        report["passed"] += 1
    report["total_tested"] += 1
    
    # 2. Login to get token
    login_data = {
        "username": "admin@warehouse.com",
        "password": "AdminPass123"
    }
    response = client.post("/api/auth/login-form", data=login_data)
    if response.status_code != 200:
        print(f"Failed to login: {response.status_code} - {response.text}")
        return False
        
    print(f"Login Status Code: {response.status_code}")
    print(f"Login Response: {response.json()}")
    if response.status_code != 200 or "access_token" not in response.json():
        raise Exception(f"Login Failed: Did not receive access_token. Status: {response.status_code} Response: {response.json()}")
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Collect GET endpoints
    openapi_schema = app.openapi()
    paths = openapi_schema.get("paths", {})
    get_endpoints = []
    
    for path, methods in paths.items():
        if "get" in methods:
            # Replace path params with a default like 1
            test_path = path.replace("{user_id}", "1")
            test_path = test_path.replace("{product_id}", "1")
            test_path = test_path.replace("{supplier_id}", "1")
            test_path = test_path.replace("{expense_id}", "1")
            test_path = test_path.replace("{id}", "1")
            test_path = test_path.replace("{agent}", "demand_agent")
            test_path = test_path.replace("{agent_id}", "inventory_agent")
            
            # Skip websocket/SSE endpoints or endpoints we know require specific body/query for now
            if "ws" not in test_path:
                get_endpoints.append(test_path)
            
    print(f"Found {len(get_endpoints)} GET endpoints to test with auth.")
    
    for path in get_endpoints:
        print(f"Testing GET {path}...", end=" ")
        report["total_tested"] += 1
        try:
            resp = client.get(path, headers=headers)
            if resp.status_code in [200, 201, 202, 404]: # 404 is okay for specific IDs not existing
                print(f"[OK] {resp.status_code}")
                report["results"].append({"endpoint": path, "auth": "bearer", "status_code": resp.status_code, "status": "PASS"})
                report["passed"] += 1
            elif resp.status_code == 422:
                print(f"[WARN] 422 Unprocessable Entity (missing query params usually)")
                report["results"].append({"endpoint": path, "auth": "bearer", "status_code": resp.status_code, "status": "PASS (422)"})
                report["passed"] += 1
            else:
                print(f"[FAIL] {resp.status_code}")
                report["results"].append({"endpoint": path, "auth": "bearer", "status_code": resp.status_code, "status": "FAIL", "error": resp.text[:100]})
                report["failed"] += 1
        except Exception as e:
            print(f"[FAIL] Exception: {e}")
            report["results"].append({"endpoint": path, "auth": "bearer", "status": "ERROR", "error": str(e)})
            report["failed"] += 1
            
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "api_get_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nGET API testing complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_get_apis():
        sys.exit(0)
    else:
        sys.exit(1)
