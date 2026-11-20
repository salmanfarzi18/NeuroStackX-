import asyncio
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.core.database import SessionLocal
from app.models.models import Product, Supplier, ProductBatch, ExpiryAssessment, ExpiryAlert, ExpiryStatistic
from app.agents.expiry_agent.service import ExpiryAgentService

def run_validation():
    db = SessionLocal()
    
    # 1. Clean previous data
    db.query(ExpiryAlert).delete()
    db.query(ExpiryAssessment).delete()
    db.query(ExpiryStatistic).delete()
    db.commit()

    # 2. Get a product and supplier
    product = db.query(Product).first()
    supplier = db.query(Supplier).first()
    if not product or not supplier:
        print("Need at least one product and supplier in DB to run validation.")
        db.close()
        return

    # Delete existing active batches for this product to isolate test
    db.query(ProductBatch).filter(ProductBatch.product_id == product.id).delete()
    db.commit()

    current_date = datetime.utcnow()

    # Create Scenarios 1-5
    scenarios = [
        {"desc": "Scenario 1 (90 Days, LOW)", "days": 90, "qty": 100},
        {"desc": "Scenario 2 (25 Days, HIGH)", "days": 25, "qty": 50},
        {"desc": "Scenario 3 (10 Days, CRITICAL)", "days": 10, "qty": 30},
        {"desc": "Scenario 4 (3 Days, EMERGENCY)", "days": 3, "qty": 20},
        {"desc": "Scenario 5 (Expired, EXPIRED)", "days": -5, "qty": 10},
    ]

    for i, s in enumerate(scenarios):
        batch = ProductBatch(
            product_id=product.id,
            supplier_id=supplier.id,
            barcode=f"VAL-PHASE9-BC{i}",
            batch_number=f"VAL-PHASE9-B{i}",
            quantity=s["qty"],
            remaining_quantity=s["qty"],
            manufacturing_date=current_date - timedelta(days=30),
            expiry_date=current_date + timedelta(days=s["days"]),
            status="ACTIVE"
        )
        db.add(batch)
    db.commit()

    print("Phase 9 Validation - Seeded Test Batches.")

    # Run Expiry Agent
    service = ExpiryAgentService(db)
    result = service.run_assessment()
    print(f"Agent Run Result: {result}")

    # Generate Report
    assessments = db.query(ExpiryAssessment).filter(ExpiryAssessment.batch_number.like('VAL-PHASE9-%')).order_by(ExpiryAssessment.days_remaining.desc()).all()
    
    with open("phase9_validation_report.md", "w", encoding="utf-8") as f:
        f.write("# Phase 9 Validation Report\n\n")
        
        all_passed = True
        
        for a in assessments:
            if a.days_remaining > 60:
                expected_level = "LOW"
            elif a.days_remaining > 14:
                expected_level = "HIGH"
            elif a.days_remaining > 6:
                expected_level = "CRITICAL"
            elif a.days_remaining >= 0:
                expected_level = "EMERGENCY"
            else:
                expected_level = "EXPIRED"

            passed = (a.risk_level == expected_level)
            if not passed:
                all_passed = False
                
            f.write(f"## {a.batch_number}\n")
            f.write(f"- Days Remaining: {a.days_remaining}\n")
            f.write(f"- Expected Level: {expected_level}\n")
            f.write(f"- Actual Level: {a.risk_level}\n")
            f.write(f"- Priority: {a.priority_level}\n")
            f.write(f"- Est Loss: ${a.estimated_loss}\n")
            f.write(f"- Est Recovery: ${a.estimated_recovery_value}\n")
            f.write(f"- Action: {a.action_required}\n")
            f.write(f"- Result: {'✅ PASSED' if passed else '❌ FAILED'}\n\n")

        # Check API / AI Integration
        # We can't easily test AI prompt here, but we can verify tables.
        alerts = db.query(ExpiryAlert).count()
        stats = db.query(ExpiryStatistic).count()
        
        f.write("## Overall Integrations\n")
        f.write(f"- Alerts Generated: {alerts} {'✅ PASSED' if alerts > 0 else '❌ FAILED'}\n")
        f.write(f"- Stats Generated: {stats} {'✅ PASSED' if stats > 0 else '❌ FAILED'}\n\n")

        if all_passed and alerts > 0 and stats > 0:
            f.write("## FINAL RESULT\n\nPHASE 9 APPROVED ✅\n")
            print("PHASE 9 APPROVED")
        else:
            f.write("## FINAL RESULT\n\nPHASE 9 REJECTED ❌\n")
            print("PHASE 9 REJECTED")

    db.close()

if __name__ == "__main__":
    run_validation()
