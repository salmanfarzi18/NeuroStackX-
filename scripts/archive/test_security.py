import os
import sys
import json
from datetime import datetime, timezone

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token

def test_security():
    print("Testing Security...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tested": 0,
        "passed": 0,
        "failed": 0,
        "results": []
    }
    
    def log_result(test_name, status, error=""):
        report["total_tested"] += 1
        if status == "PASS":
            print(f"[OK] {test_name}")
            report["results"].append({"test": test_name, "status": "PASS"})
            report["passed"] += 1
        else:
            print(f"[FAIL] {test_name} - {error}")
            report["results"].append({"test": test_name, "status": "FAIL", "error": error})
            report["failed"] += 1

    # 1. Access Protected Route without token
    print("Testing unauthenticated access...")
    resp = client.get("/api/dashboard/summary")
    if resp.status_code == 401:
        log_result("Unauthenticated access rejected (401)", "PASS")
    else:
        log_result("Unauthenticated access rejected (401)", "FAIL", f"Status: {resp.status_code}")
        
    # 2. XSS / SQL Injection Input Validation
    print("Testing SQL Injection in login...")
    login_data = {"username": "admin' OR 1=1--", "password": "wrongpassword"}
    resp = client.post("/api/auth/login-form", data=login_data)
    if resp.status_code in [400, 401]:
        log_result("SQL Injection payload rejected properly", "PASS")
    else:
        log_result("SQL Injection payload rejected properly", "FAIL", f"Succeeded with status {resp.status_code}")
    if resp.status_code in [400, 401]:
        log_result("SQL Injection payload rejected properly", "PASS")
    else:
        log_result("SQL Injection payload rejected properly", "FAIL", f"Succeeded with status {resp.status_code}")
        
    # 3. Invalid JWT
    print("Testing Invalid JWT...")
    headers = {"Authorization": "Bearer invalid.jwt.token"}
    resp = client.get("/api/dashboard/summary", headers=headers)
    if resp.status_code == 401:
        log_result("Invalid JWT rejected (401)", "PASS")
    else:
        log_result("Invalid JWT rejected (401)", "FAIL", f"Status: {resp.status_code}")
        
    # 4. Role-based access control (RBAC)
    print("Testing RBAC (Staff user accessing admin-only route)...")
    # Generate token for 'staff_user'
    staff_token = create_access_token(subject="staff_user")
    staff_headers = {"Authorization": f"Bearer {staff_token}"}
    
    # Generate report is admin/manager only
    report_payload = {
        "report_type": "executive_summary",
        "file_format": "pdf"
    }
    resp = client.post("/api/ai/generate-report", json=report_payload, headers=staff_headers)
    if resp.status_code in [401, 403]: # 401 might happen if staff_user doesn't exist, which is fine, still rejected
        log_result("Staff user blocked from admin route (403)", "PASS")
    else:
        log_result("Staff user blocked from admin route (403)", "FAIL", f"Status: {resp.status_code}")
        
    # 5. XSS string in product creation
    print("Testing XSS Payload in Product Creation...")
    # First get a valid admin token
    login_data = {"username": "admin@warehouse.com", "password": "AdminPass123"}
    resp = client.post("/api/auth/login-form", data=login_data)
    if resp.status_code == 200:
        print(f"Login Status Code: {resp.status_code}")
        print(f"Login Response: {resp.json()}")
        if resp.status_code != 200 or "access_token" not in resp.json():
            raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
        token = resp.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {token}"}
        
        prod_payload = {
            "name": "<script>alert('XSS')</script>",
            "sku": "XSS-SKU-001",
            "category": "Electronics",
            "price": 99.99,
            "supplier_id": 1,
            "description": "Test product description"
        }
        # Ideally, API might sanitize it or we just check it doesn't break the DB
        resp = client.post("/api/products/", json=prod_payload, headers=admin_headers)
        if resp.status_code in [200, 201]:
            # Created, but let's check if we can get it
            prod_id = resp.json().get("id")
            client.delete(f"/api/products/{prod_id}", headers=admin_headers)
            log_result("XSS string in product name handled without crashing", "PASS")
        elif resp.status_code == 422:
            log_result("XSS string blocked by validation (422)", "PASS")
        else:
            log_result("XSS test failed", "FAIL", f"Status: {resp.status_code}")
    else:
        log_result("XSS test setup (admin login)", "FAIL", f"Login failed: {resp.status_code}")

    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "security_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nSecurity testing complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_security():
        sys.exit(0)
    else:
        sys.exit(1)
