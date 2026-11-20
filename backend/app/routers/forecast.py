from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user
from app.agents.demand_agent.service import DemandAgentService

router = APIRouter(prefix="/forecast", tags=["forecast"])

@router.get("/all")
def get_all_forecasts(
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """
    Returns the Demand Intelligence Summary object for all products in the warehouse.
    Standardized schema for Month 4/5 integration.
    """
    service = DemandAgentService(db)
    return service.get_all_demand_summaries()

@router.get("/product/{id}")
def get_product_forecast(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Returns the Demand Intelligence Summary object for a single product.
    """
    product = db.query(models.Product).filter(models.Product.id == id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    service = DemandAgentService(db)
    try:
        return service.get_demand_summary(id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/top-demand")
def get_top_demand_products(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Returns the top 5 products sorted by forecasted 7-day demand volume.
    """
    service = DemandAgentService(db)
    summaries = service.get_all_demand_summaries()
    # Sort descending by forecast_7_day
    sorted_summaries = sorted(summaries, key=lambda x: x["forecast_7_day"], reverse=True)
    return sorted_summaries[:5]

@router.get("/stockout-risk")
def get_stockout_risk_products(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Returns products that are flagged with Critical or High stock-out risk.
    """
    service = DemandAgentService(db)
    summaries = service.get_all_demand_summaries()
    at_risk = [s for s in summaries if s["risk_level"] in ["Critical", "High"]]
    return at_risk

@router.post("/run")
async def run_forecast_generation(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Manually triggers retraining and forecast prediction sequences.
    """
    service = DemandAgentService(db)
    try:
        await service.run_pipeline()
        return {"status": "success", "message": "Forecasting pipeline executed successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline run failed: {str(e)}")
