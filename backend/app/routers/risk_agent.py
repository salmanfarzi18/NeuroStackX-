from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.models.models import RiskAssessment, Product
from app.agents.risk_agent.service import RiskAgentService
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/api/agents/risk", tags=["Risk Agent"])

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_risk_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Risk Detection Agent for all products."""
    service = RiskAgentService(db)
    products = db.query(Product).all()
    results = []
    for p in products:
        result = service.run_for_product(p.id)
        results.extend(result)
    return {"agent": "risk_agent", "results": results, "assessments_generated": len(results)}

@router.post("/run/{product_id}")
def run_risk_agent_single(
    product_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Risk Agent for a single product."""
    service = RiskAgentService(db)
    results = service.run_for_product(product_id)
    return results or {"message": "Product not found"}

@router.get("/assessments")
def get_risk_assessments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets all risk assessments."""
    recs = db.query(RiskAssessment).all()
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else "Unknown",
            "risk_type": r.risk_type,
            "risk_level": r.risk_level,
            "risk_score": r.risk_score,
            "mitigation_plan": r.mitigation_plan,
            "confidence_score": r.confidence_score,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in recs
    ]

@router.get("/matrix")
def get_risk_matrix(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets risk matrix summary grouped by risk type and level."""
    assessments = db.query(RiskAssessment).all()
    matrix = {}
    for a in assessments:
        key = f"{a.risk_type}_{a.risk_level}"
        if key not in matrix:
            matrix[key] = {"risk_type": a.risk_type, "risk_level": a.risk_level, "count": 0, "avg_score": 0.0}
        matrix[key]["count"] += 1
        matrix[key]["avg_score"] += a.risk_score
    
    for key in matrix:
        matrix[key]["avg_score"] = round(matrix[key]["avg_score"] / matrix[key]["count"], 2)
    
    return list(matrix.values())
