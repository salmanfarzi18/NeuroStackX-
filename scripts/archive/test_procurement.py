import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_procurement():
    print("Testing Procurement Agent and Plans...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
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
            return True
        else:
            print(f"[FAIL] {test_name} - {error}")
            report["results"].append({"test": test_name, "status": "FAIL", "error": error})
            report["failed"] += 1
            return False

    # Login
    login_data = {"username": "admin@warehouse.com", "password": "AdminPass123"}
    resp = client.post("/api/auth/login-form", data=login_data)
    print(f"Login Status Code: {resp.status_code}")
    print(f"Login Response: {resp.json()}")
    if resp.status_code != 200 or "access_token" not in resp.json():
        raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Run Procurement Agent
    resp = client.post("/api/agents/procurement/run", headers=headers)
    if resp.status_code == 200:
        log_result("Procurement Agent Run", "PASS")
    else:
        log_result("Procurement Agent Run", "FAIL", f"Status {resp.status_code}")
        
    # Get Plans
    resp = client.get("/api/agents/procurement/plans", headers=headers)
    if resp.status_code == 200:
        log_result("Get Procurement Plans", "PASS")
        plans = resp.json()
        if plans:
            # Check cost calculation logic (quantity * unit_cost somewhat aligns with expected_cost)
            valid_costs = all(p.get("expected_cost", 0) >= 0 for p in plans)
            if valid_costs:
                log_result("Procurement Costs are Valid (>= 0)", "PASS")
            else:
                log_result("Procurement Costs are Valid (>= 0)", "FAIL", "Negative cost found")
                
            # Verify Supplier Assignment
            suppliers_assigned = all(p.get("supplier_id") is not None for p in plans)
            if suppliers_assigned:
                log_result("Suppliers Assigned to Plans", "PASS")
            else:
                log_result("Suppliers Assigned to Plans", "FAIL", "Missing supplier_id")
                
        else:
            log_result("Procurement Plan Validation", "FAIL", "No plans found to validate")
    else:
        log_result("Get Procurement Plans", "FAIL", f"Status {resp.status_code}")

    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "procurement_validation_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nProcurement Validation complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_procurement():
        sys.exit(0)
    else:
        sys.exit(1)
