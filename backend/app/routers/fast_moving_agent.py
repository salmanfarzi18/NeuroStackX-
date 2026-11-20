from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.routers.auth import get_current_user, check_role
from app.models.models import User
from app.agents.fast_moving_agent.service import FastMovingAgentService
from app.agents.fast_moving_agent.schemas import FastMovingAssessmentResponse, StockoutPredictionResponse, FastMovingStatisticResponse

router = APIRouter(prefix="/api/agents/fast-moving", tags=["Fast Moving Intelligence Agent"])

write_access = check_role(["admin", "manager"])

@router.post("/run")
def run_analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    service = FastMovingAgentService(db)
    service.run_analysis()
    return {"message": "Fast Moving Intelligence Engine analysis completed successfully."}

@router.get("/assessments", response_model=List[FastMovingAssessmentResponse])
def get_assessments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    return service.get_assessments()

@router.get("/high-growth", response_model=List[FastMovingAssessmentResponse])
def get_high_growth(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    assessments = service.get_assessments()
    return [a for a in assessments if a.priority_level in ["P1", "P2"]]

@router.get("/explosive-demand", response_model=List[FastMovingAssessmentResponse])
def get_explosive_demand(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    assessments = service.get_assessments()
    return [a for a in assessments if a.priority_level == "P1"]

@router.get("/stockout-risk", response_model=List[StockoutPredictionResponse])
def get_stockout_risk(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    return service.get_stockout_predictions()

@router.get("/statistics", response_model=FastMovingStatisticResponse)
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    stat = service.get_statistics()
    if not stat:
        raise HTTPException(status_code=404, detail="No statistics found.")
    return stat

@router.get("/product/{product_id}", response_model=FastMovingAssessmentResponse)
def get_product_assessment(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = FastMovingAgentService(db)
    assessments = service.get_assessments()
    for a in assessments:
        if a.product_id == product_id:
            return a
    raise HTTPException(status_code=404, detail="Assessment not found for this product.")
