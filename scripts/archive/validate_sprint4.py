"""
Sprint 4 Validation Script
Demonstrates the Executive Brain Reflection Engine in action.
"""
import asyncio
import uuid
import json
import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models.eb_models import EBExecution, EBReflection, EBPlan, EBGoal
from app.executive_brain.reflection.engine import ReflectionEngine

# Ensure tables exist
Base.metadata.create_all(bind=engine)

def generate_reports():
    db = SessionLocal()
    
    # 1. Create a dummy goal, plan, and execution if they don't exist
    goal_id = str(uuid.uuid4())
    goal = EBGoal(
        goal_id=goal_id,
        goal_text="Reduce expiry losses across perishable goods.",
        category="inventory",
        priority="high"
    )
    db.add(goal)
    
    plan_id = str(uuid.uuid4())
    plan = EBPlan(
        plan_id=plan_id,
        goal_id=goal_id,
        title="Expiry Reduction Plan",
        total_tasks=5
    )
    db.add(plan)
    
    execution_id = str(uuid.uuid4())
    execution = EBExecution(
        execution_id=execution_id,
        plan_id=plan_id,
        goal_id=goal_id,
        status="completed",
        confidence_score=0.92,
        aggregated_results_json=json.dumps({
            "total_tasks_executed": 5,
            "failed_task_results": [],
            "recommendations": ["Expedite sale of Batch A", "Mark down Batch B"]
        })
    )
    db.add(execution)
    db.commit()
    
    print(f"[Sprint 4 Validation] Created dummy execution: {execution_id}")
    
    # 2. Run Reflection Engine
    print("[Sprint 4 Validation] Running Reflection Engine...")
    reflection_id = ReflectionEngine.reflect(execution_id, db)
    
    if not reflection_id:
        print("Reflection failed!")
        return
        
    print(f"[Sprint 4 Validation] Reflection completed. ID: {reflection_id}")
    
    # 3. Retrieve Reflection and Generate Document Artifacts
    reflection = db.query(EBReflection).filter(EBReflection.reflection_id == reflection_id).first()
    
    docs_dir = "reflection_docs"
    os.makedirs(docs_dir, exist_ok=True)
    
    # Document 1: validation_report.json
    validations = [{"validator": v.validator_name, "passed": v.passed, "details": v.details} for v in reflection.validations]
    with open(os.path.join(docs_dir, "validation_report.json"), "w") as f:
        json.dump(validations, f, indent=2)
        
    # Document 2: critique_report.json
    with open(os.path.join(docs_dir, "critique_report.json"), "w") as f:
        f.write(reflection.self_critique_json or "{}")
        
    # Document 3: cross_verification.json
    with open(os.path.join(docs_dir, "cross_verification.json"), "w") as f:
        f.write(reflection.cross_verification_json or "{}")
        
    # Document 4: risk_assessment.json
    risks = [{"category": r.category, "severity": r.severity, "description": r.description, "mitigation": r.mitigation_strategy} for r in reflection.risks]
    with open(os.path.join(docs_dir, "risk_assessment.json"), "w") as f:
        json.dump(risks, f, indent=2)
        
    # Document 5: alternative_plans.json
    alternatives = [{"rank": a.rank, "title": a.title, "cost": a.cost, "risk": a.risk, "confidence": a.confidence} for a in reflection.alternatives]
    with open(os.path.join(docs_dir, "alternative_plans.json"), "w") as f:
        json.dump(alternatives, f, indent=2)
        
    # Document 6: executive_summary.md
    with open(os.path.join(docs_dir, "executive_summary.md"), "w") as f:
        f.write(reflection.executive_summary or "")
        
    print(f"[Sprint 4 Validation] Generated 6 reflection documents in ./{docs_dir}/")
    print("[Sprint 4 Validation] Success!")

if __name__ == "__main__":
    generate_reports()
