import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_exec():
    print("Testing Executive Decisions...")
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
    
    # Run Executive Agent
    resp = client.post("/api/agents/executive/run", headers=headers)
    if resp.status_code == 200:
        log_result("Executive Agent Run", "PASS")
    else:
        log_result("Executive Agent Run", "FAIL", f"Status {resp.status_code}")
        
    # Get Decisions
    resp = client.get("/api/agents/executive/decisions", headers=headers)
    if resp.status_code == 200:
        log_result("Get Decisions", "PASS")
        decisions = resp.json()
        if decisions:
            # Check decision scoring
            scores_valid = all(0 <= d.get("executive_score", 0) <= 100 for d in decisions)
            if scores_valid:
                log_result("Decision Scoring is Valid (0-100)", "PASS")
            else:
                log_result("Decision Scoring is Valid (0-100)", "FAIL", "Score out of range")
                
            # Check status transitions
            dec_id = decisions[0]["id"]
            res = client.put(f"/api/dashboard/executive-decisions/{dec_id}", json={"status": "Approved"}, headers=headers)
            if res.status_code == 200 and res.json().get("status") == "Approved":
                log_result("Decision Status Update (Pending -> Approved)", "PASS")
            else:
                log_result("Decision Status Update (Pending -> Approved)", "FAIL", "Could not approve decision")
        else:
            log_result("Decision Validation", "FAIL", "No decisions found to validate")
    else:
        log_result("Get Decisions", "FAIL", f"Status {resp.status_code}")
        
    # Check conflicts
    resp = client.get("/api/agents/executive/conflicts", headers=headers)
    if resp.status_code == 200:
        log_result("Get Conflicts", "PASS")
    else:
        log_result("Get Conflicts", "FAIL", f"Status {resp.status_code}")

    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "exec_validation_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nExecutive Validation complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_exec():
        sys.exit(0)
    else:
        sys.exit(1)
