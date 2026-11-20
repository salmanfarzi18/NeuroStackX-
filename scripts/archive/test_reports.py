import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_reports():
    print("Testing Report Generation...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_tested": 0,
        "passed": 0,
        "failed": 0,
        "results": []
    }
    
    # Login
    login_data = {"username": "admin@warehouse.com", "password": "AdminPass123"}
    resp = client.post("/api/auth/login-form", data=login_data)
    print(f"Login Status Code: {resp.status_code}")
    print(f"Login Response: {resp.json()}")
    if resp.status_code != 200 or "access_token" not in resp.json():
        raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    formats = ["pdf", "excel", "csv", "html"]
    
    for fmt in formats:
        report["total_tested"] += 1
        payload = {
            "report_type": "executive_summary",
            "file_format": fmt
        }
        resp = client.post("/api/ai/generate-report", json=payload, headers=headers)
        if resp.status_code == 200:
            data = resp.json()
            print(f"[OK] {fmt.upper()} report generated")
            
            # Check if file exists on disk
            file_path = data.get("file_path", "")
            if not file_path:
                url = data.get('file_url', '')
                if url.startswith("/reports/"):
                    filename = url.replace("/reports/", "")
                    file_path = os.path.join(base_dir, "reports", filename)
            
            if file_path and os.path.exists(file_path):
                print(f"  -> File exists on disk at {file_path}")
                report["results"].append({"format": fmt, "status": "PASS", "path": file_path})
                report["passed"] += 1
            else:
                print(f"  -> [FAIL] File not found on disk at {file_path}")
                report["results"].append({"format": fmt, "status": "FAIL", "error": "File not found on disk"})
                report["failed"] += 1
        else:
            print(f"[FAIL] {fmt.upper()} report generation failed: {resp.status_code} {resp.text}")
            report["results"].append({"format": fmt, "status": "FAIL", "error": f"API Error {resp.status_code}"})
            report["failed"] += 1
            
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "reporting_validation_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nReport Validation complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_reports():
        sys.exit(0)
    else:
        sys.exit(1)

