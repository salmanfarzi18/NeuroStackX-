import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_post_apis():
    print("Testing POST/PUT/DELETE APIs...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_tested": 0,
        "passed": 0,
        "failed": 0,
        "results": []
    }
    
    def log_result(endpoint, method, status_code, expected_codes, error=""):
        report["total_tested"] += 1
        if status_code in expected_codes:
            print(f"[OK] {method} {endpoint} - {status_code}")
            report["results"].append({"endpoint": endpoint, "method": method, "status_code": status_code, "status": "PASS"})
            report["passed"] += 1
            return True
        else:
            print(f"[FAIL] {method} {endpoint} - {status_code} - {error}")
            report["results"].append({"endpoint": endpoint, "method": method, "status_code": status_code, "status": "FAIL", "error": error})
            report["failed"] += 1
            return False

    # 1. Login
    login_data = {
        "username": "admin@warehouse.com",
        "password": "AdminPass123"
    }
    resp = client.post("/api/auth/login-form", data=login_data)
    print(f"Login Status Code: {resp.status_code}")
    print(f"Login Response: {resp.json()}")
    if resp.status_code != 200 or "access_token" not in resp.json():
        raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    log_result("/api/auth/login-form", "POST", resp.status_code, [200], resp.text)
    
    # 2. Product CRUD
    # Create
    prod_payload = {
        "name": "Test Product",
        "sku": "TEST-SKU-001",
        "category": "Electronics",
        "price": 99.99,
        "supplier_id": 1,
        "description": "Test product description"
    }
    resp = client.post("/api/products/", json=prod_payload, headers=headers)
    log_result("/api/products/", "POST", resp.status_code, [200, 201], resp.text)
    prod_id = None
    if resp.status_code in [200, 201]:
        prod_id = resp.json().get("id")
        
    # Update
    if prod_id:
        update_payload = {"price": 109.99}
        resp = client.put(f"/api/products/{prod_id}", json=update_payload, headers=headers)
        log_result(f"/api/products/{prod_id}", "PUT", resp.status_code, [200], resp.text)
        
        # Delete
        resp = client.delete(f"/api/products/{prod_id}", headers=headers)
        log_result(f"/api/products/{prod_id}", "DELETE", resp.status_code, [200, 204], resp.text)

    # 3. Trigger Agent Endpoints
    resp = client.post("/api/agents/orchestrator/run-all", headers=headers)
    log_result("/api/agents/orchestrator/run-all", "POST", resp.status_code, [200], resp.text)
    
    resp = client.post("/api/agents/executive/run", headers=headers)
    log_result("/api/agents/executive/run", "POST", resp.status_code, [200], resp.text)
    
    resp = client.post("/api/agents/procurement/run", headers=headers)
    log_result("/api/agents/procurement/run", "POST", resp.status_code, [200], resp.text)
    
    # 4. Report Generation
    report_payload = {
        "report_type": "executive_summary",
        "file_format": "csv"
    }
    resp = client.post("/api/ai/generate-report", json=report_payload, headers=headers)
    log_result("/api/ai/generate-report", "POST", resp.status_code, [200], resp.text)
    
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "api_post_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nPOST/PUT/DELETE API testing complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_post_apis():
        sys.exit(0)
    else:
        sys.exit(1)
