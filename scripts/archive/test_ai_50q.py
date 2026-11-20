import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_ai_50_questions():
    print("Testing Generative AI (50 Business Questions)...")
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
    
    # 50 Questions List
    questions = [
        # Inventory (10)
        "What is our current inventory level for Rice?",
        "Why was Rice reordered recently?",
        "Are there any low stock products currently?",
        "What is the safety stock for Soft Drinks?",
        "Which products have the most inventory?",
        "Give me a summary of inventory health.",
        "How much Chocolate do we have?",
        "What are the recommended reorder points for our top 3 products?",
        "Are we overstocked on anything?",
        "Explain the inventory recommendation for SCENARIO-RICE.",
        
        # Sales & Revenue (10)
        "What were our total sales yesterday?",
        "Which product generated the most revenue last week?",
        "Is Soft Drinks selling well?",
        "Give me a sales summary.",
        "What is the profit margin for Chocolate?",
        "Are sales increasing or decreasing?",
        "Tell me about the sales trends for Electronics.",
        "How much revenue did Supplier A generate for us?",
        "Compare sales of Rice vs Chocolate.",
        "What is the expected revenue for the next 30 days?",
        
        # Risk (10)
        "Which products are considered high risk?",
        "Is there any supplier risk associated with Supplier B?",
        "What is the mitigation plan for Soft Drinks stockout risk?",
        "Summarize the risk assessment for Rice.",
        "Are there any critical risks right now?",
        "How does the risk agent evaluate demand volatility?",
        "What is the overall warehouse risk score?",
        "Are there any risks related to overstocking?",
        "Explain the risk level for our top selling product.",
        "Do we have any supplier delays expected?",
        
        # Procurement (10)
        "Why was Supplier A selected for the recent Rice procurement?",
        "What are the pending procurement plans?",
        "How much will the next procurement order cost?",
        "What is the expected delivery date for the latest order?",
        "Can we switch suppliers for Chocolate to save costs?",
        "Explain the cost savings for the Soft Drinks procurement plan.",
        "Are there any procurement plans that need approval?",
        "What is the priority of the current procurement plans?",
        "Summarize the cost optimization recommendations.",
        "Why did the procurement agent suggest ordering 100 units of Rice?",
        
        # Executive (10)
        "Give me an executive summary of the warehouse.",
        "Were there any conflicts between agents recently?",
        "How was the budget constraint conflict resolved?",
        "Explain the executive decision for SCENARIO-RICE.",
        "What is the overall intelligence score of the warehouse?",
        "What were the most important decisions made today?",
        "Summarize the Executive Knowledge Base.",
        "What is the Insight of the Day?",
        "How confident is the system in its recent decisions?",
        "What actions require my immediate attention?"
    ]
    
    for i, q in enumerate(questions):
        report["total_tested"] += 1
        print(f"[{i+1}/50] Testing Q: '{q}'...", end=" ")
        
        try:
            res = client.post("/api/ai/chat", json={"message": q}, headers=headers)
            if res.status_code == 200:
                data = res.json()
                text = data.get("text", "")
                conf = data.get("confidence_score", 0)
                
                if text and 0 <= conf <= 1.0:
                    print(f"[PASS] (Conf: {conf})")
                    report["results"].append({"question": q, "status": "PASS", "confidence": conf})
                    report["passed"] += 1
                else:
                    print(f"[FAIL] Empty response or invalid confidence: {data}")
                    report["results"].append({"question": q, "status": "FAIL", "error": "Invalid response format"})
                    report["failed"] += 1
            else:
                print(f"[FAIL] API Error {res.status_code}")
                report["results"].append({"question": q, "status": "FAIL", "error": f"API Error {res.status_code}"})
                report["failed"] += 1
        except Exception as e:
            print(f"[FAIL] Exception: {e}")
            report["results"].append({"question": q, "status": "FAIL", "error": str(e)})
            report["failed"] += 1

    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "ai_50q_validation_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nAI 50-Questions Validation complete. Passed: {report['passed']}/{report['total_tested']}")
    return report["failed"] == 0

if __name__ == "__main__":
    if test_ai_50_questions():
        sys.exit(0)
    else:
        sys.exit(1)
