from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Any
from app.core.database import get_db
from .service import PromotionAgentService
from .schemas import (
    PromotionCampaignResponse, 
    PromotionRecommendationResponse, 
    PromotionStatisticResponse
)
from app.models.models import PromotionCampaign

router = APIRouter(prefix="/api/promotion-agent", tags=["Promotion Intelligence Agent"])

@router.post("/run")
def run_promotion_agent(db: Session = Depends(get_db)):
    """
    Executes the promotion intelligence pipeline.
    """
    service = PromotionAgentService(db)
    service.generate_promotions()
    return {"message": "Promotion Agent execution completed"}

@router.get("/campaigns", response_model=List[PromotionCampaignResponse])
def get_campaigns(db: Session = Depends(get_db)):
    service = PromotionAgentService(db)
    return service.get_campaigns()

@router.get("/recommendations", response_model=List[PromotionRecommendationResponse])
def get_recommendations(db: Session = Depends(get_db)):
    service = PromotionAgentService(db)
    return service.get_recommendations()

@router.get("/high-priority", response_model=List[PromotionCampaignResponse])
def get_high_priority_campaigns(db: Session = Depends(get_db)):
    service = PromotionAgentService(db)
    return service.get_high_priority()

@router.get("/statistics", response_model=PromotionStatisticResponse)
def get_statistics(db: Session = Depends(get_db)):
    service = PromotionAgentService(db)
    stat = service.get_statistics()
    if not stat:
        raise HTTPException(status_code=404, detail="No statistics found")
    return stat

@router.get("/product/{id}", response_model=List[PromotionCampaignResponse])
def get_product_campaigns(id: int, db: Session = Depends(get_db)):
    campaigns = db.query(PromotionCampaign).filter(PromotionCampaign.product_id == id).all()
    return campaigns

@router.put("/campaign/{id}", response_model=PromotionCampaignResponse)
def update_campaign(id: int, status: str, db: Session = Depends(get_db)):
    campaign = db.query(PromotionCampaign).filter(PromotionCampaign.id == id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    campaign.status = status
    db.commit()
    db.refresh(campaign)
    return campaign
