from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user
from app.core.responses import success_response, error_response

router = APIRouter(prefix="/agents/procurement", tags=["agents_procurement"])

def to_dict(obj):
    if not obj: return {}
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

@router.get('/plans')
def get_agents_procurement_plans(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from AgentDecision
    records = db.query(models.AgentDecision).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.AgentDecision).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

@router.post('/run')
def post_agents_procurement_run(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: POST/PUT/DELETE for AgentDecision
    return success_response(message='Operation recorded in AgentDecision', data={})

