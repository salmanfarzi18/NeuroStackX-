from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.models.models import InventoryRecommendation, Product
from app.agents.inventory_agent.service import InventoryAgentService
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/api/agents/inventory", tags=["Inventory Agent"])

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_inventory_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Inventory Optimization Agent for all products."""
    service = InventoryAgentService(db)
    products = db.query(Product).all()
    results = []
    for p in products:
        result = service.run_for_product(p.id)
        if result:
            results.append(result)
    return {"agent": "inventory_agent", "results": results, "products_analyzed": len(results)}

@router.post("/run/{product_id}")
def run_inventory_agent_single(
    product_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Inventory Agent for a single product."""
    service = InventoryAgentService(db)
    result = service.run_for_product(product_id)
    return result or {"message": "Product not found"}

@router.get("/recommendations")
def get_inventory_recommendations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets all inventory recommendations."""
    recs = db.query(InventoryRecommendation).all()
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else "Unknown",
            "current_stock": r.current_stock,
            "forecast_demand": r.forecast_demand,
            "safety_stock": r.safety_stock,
            "recommended_order_quantity": r.recommended_order_quantity,
            "inventory_health_score": r.inventory_health_score,
            "confidence_score": r.confidence_score,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in recs
    ]
