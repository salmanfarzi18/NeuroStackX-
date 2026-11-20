import os
import sys
import time
import json
from datetime import datetime, timezone

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_performance():
    print("Testing Performance Targets...")
    client = TestClient(app)
    
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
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
    
    results = {}
    
    # 1. Dashboard (Summary + Widgets)
    start = time.time()
    client.get("/api/dashboard/summary", headers=headers)
    client.get("/api/dashboard/widgets", headers=headers)
    end = time.time()
    results["Dashboard Load"] = end - start
    
    # 2. AI Response
    start = time.time()
    client.post("/api/ai/chat", json={"message": "Give me an overview of warehouse risks"}, headers=headers)
    end = time.time()
    results["AI Response"] = end - start
    
    # 3. Report Generation
    start = time.time()
    client.post("/api/ai/generate-report", json={"report_type": "executive_summary", "file_format": "pdf"}, headers=headers)
    end = time.time()
    results["Report Generation"] = end - start
    
    # 4. Agent Runtime (Orchestrator run-all)
    start = time.time()
    client.post("/api/agents/orchestrator/run-all", headers=headers)
    end = time.time()
    results["Agent Runtime"] = end - start
    
    # 5. Products List API
    start = time.time()
    client.get("/api/products/", headers=headers)
    end = time.time()
    results["API Response (Products List)"] = end - start
    
    targets = {
        "Dashboard Load": 2.0,
        "API Response (Products List)": 0.5,
        "AI Response": 5.0,
        "Report Generation": 15.0,
        "Agent Runtime": 10.0
    }
    
    print("\nPerformance Results:")
    for key, value in results.items():
        report["total_tested"] += 1
        target = targets[key]
        if value < target:
            print(f"[OK] {key}: {value:.2f}s (Target: < {target}s)")
            report["results"].append({"metric": key, "time_seconds": value, "target_seconds": target, "status": "PASS"})
            report["passed"] += 1
        else:
            print(f"[FAIL] {key}: {value:.2f}s (Target: < {target}s)")
            report["results"].append({"metric": key, "time_seconds": value, "target_seconds": target, "status": "FAIL"})
            report["failed"] += 1
            
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "performance_benchmark.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nPerformance Benchmark complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_performance():
        sys.exit(0)
    else:
        sys.exit(1)
