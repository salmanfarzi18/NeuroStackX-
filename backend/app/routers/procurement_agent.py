from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.agents.procurement_agent.service import ProcurementAgentService
from app.agents.procurement_agent.schemas import ProcurementPlanResponse
from typing import List
from app.routers.auth import get_current_user, check_role

router = APIRouter()

write_access = check_role(["admin", "manager"])

@router.post("/run", response_model=List[ProcurementPlanResponse])
def run_procurement_agent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """
    Manually triggers the Procurement Agent to process any pending Executive Decisions.
    """
    service = ProcurementAgentService(db)
    return service.run_procurement_generation()

@router.get("/plans", response_model=List[ProcurementPlanResponse])
def get_procurement_plans(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Gets all generated procurement plans.
    """
    service = ProcurementAgentService(db)
    return service.get_plans()
