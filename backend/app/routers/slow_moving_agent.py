from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.models.models import PromotionRecommendation, Product
from app.agents.slow_moving_agent.service import SlowMovingAgentService
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/api/agents/slow-moving", tags=["Slow Moving Agent"])

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_slow_moving_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Slow Moving Agent for all products."""
    service = SlowMovingAgentService(db)
    products = db.query(Product).all()
    results = []
    for p in products:
        result = service.run_for_product(p.id)
        results.extend(result)
    return {"agent": "slow_moving_agent", "results": results, "suggestions_generated": len(results)}

@router.post("/run/{product_id}")
def run_slow_moving_agent_single(
    product_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs the Slow Moving Agent for a single product."""
    service = SlowMovingAgentService(db)
    results = service.run_for_product(product_id)
    return results or {"message": "Product not found or not slow-moving"}

@router.get("/promotions")
def get_promotion_recommendations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets all promotion recommendations."""
    recs = db.query(PromotionRecommendation).filter(PromotionRecommendation.risk_source == "SLOW_MOVING").all()
    results = []
    for r in recs:
        unified_rec = db.query(models.Recommendation).filter(
            models.Recommendation.product_id == r.product_id,
            models.Recommendation.agent_id == "slow_moving_agent"
        ).first()
        results.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else "Unknown",
            "recommendation_type": r.recommended_campaign.lower() if r.recommended_campaign else "clearance",
            "recommendation_text": unified_rec.description if unified_rec else f"Implement a {r.recommended_campaign.lower()} strategy.",
            "expected_inventory_reduction": int(r.expected_loss_prevented or 0),
            "confidence_score": r.confidence_score,
            "created_at": r.created_at.isoformat() if r.created_at else None
        })
    return results
