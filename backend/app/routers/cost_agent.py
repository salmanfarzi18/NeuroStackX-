from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.models.models import CostRecommendation, Product
from app.agents.cost_agent.service import CostAgentService
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/api/agents/cost", tags=["Cost Agent"])

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_cost_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Cost Optimization Agent for all products."""
    service = CostAgentService(db)
    products = db.query(Product).all()
    results = []
    for p in products:
        result = service.run_for_product(p.id)
        if result:
            results.append(result)
    return {"agent": "cost_agent", "results": results, "products_analyzed": len(results)}

@router.post("/run/{product_id}")
def run_cost_agent_single(
    product_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Cost Agent for a single product."""
    service = CostAgentService(db)
    result = service.run_for_product(product_id)
    return result or {"message": "Product not found"}

@router.get("/recommendations")
def get_cost_recommendations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets all cost recommendations."""
    recs = db.query(CostRecommendation).all()
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else "Unknown",
            "supplier_id": r.supplier_id,
            "selected_supplier": r.selected_supplier,
            "procurement_cost": r.procurement_cost,
            "estimated_savings": r.estimated_savings,
            "budget_status": r.budget_status,
            "confidence_score": r.confidence_score,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in recs
    ]
