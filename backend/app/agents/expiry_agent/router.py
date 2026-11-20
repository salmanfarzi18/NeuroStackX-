from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.expiry_agent.schemas import (
    ExpiryAssessmentResponse, 
    ExpiryStatisticResponse, 
    RunAssessmentResponse
)

router = APIRouter(prefix="/api/expiry-agent", tags=["Expiry Agent"])

@router.post("/run", response_model=RunAssessmentResponse)
def run_expiry_assessment(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    try:
        result = service.run_assessment()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/assessments", response_model=List[ExpiryAssessmentResponse])
def get_all_assessments(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    return service.get_assessments()

@router.get("/critical", response_model=List[ExpiryAssessmentResponse])
def get_critical_inventory(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    return service.get_critical()

@router.get("/emergency", response_model=List[ExpiryAssessmentResponse])
def get_emergency_inventory(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    return service.get_emergency()

@router.get("/expired", response_model=List[ExpiryAssessmentResponse])
def get_expired_inventory(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    return service.get_expired()

@router.get("/statistics", response_model=ExpiryStatisticResponse)
def get_expiry_statistics(db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    stats = service.get_latest_statistics()
    if not stats:
        raise HTTPException(status_code=404, detail="No statistics found.")
    return stats

@router.get("/product/{id}", response_model=List[ExpiryAssessmentResponse])
def get_product_assessments(id: int, db: Session = Depends(get_db)):
    service = ExpiryAgentService(db)
    return service.get_product_assessments(id)
