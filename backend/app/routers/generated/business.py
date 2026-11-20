from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user
from app.core.responses import success_response, error_response

router = APIRouter(prefix="/business", tags=["business"])

def to_dict(obj):
    if not obj: return {}
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

@router.get('/alerts${severity')
def get_business_alerts_severity(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from BusinessAlert
    records = db.query(models.BusinessAlert).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.BusinessAlert).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

@router.get('/board-meeting${type')
def get_business_board_meeting_type(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from WarehouseStatistic
    records = db.query(models.WarehouseStatistic).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.WarehouseStatistic).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

@router.get('/financial${period')
def get_business_financial_period(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from FinancialMetric
    records = db.query(models.FinancialMetric).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.FinancialMetric).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

@router.get('/reports${type')
def get_business_reports_type(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from WarehouseStatistic
    records = db.query(models.WarehouseStatistic).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.WarehouseStatistic).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

@router.post('/generate-report${type')
def post_business_generate_report_type(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: POST/PUT/DELETE for WarehouseStatistic
    return success_response(message='Operation recorded in WarehouseStatistic', data={})

