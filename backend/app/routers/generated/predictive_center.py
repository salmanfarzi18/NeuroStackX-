from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user
from app.core.responses import success_response, error_response

router = APIRouter(prefix="/predictive-center", tags=["predictive_center"])

def to_dict(obj):
    if not obj: return {}
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

@router.get('/predictions${queryStr')
def get_predictive_center_predictions_queryStr(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Auto-generated logic: GET records from PredictionResult
    records = db.query(models.PredictionResult).limit(50).all()
    data = [to_dict(r) for r in records]
    count = db.query(models.PredictionResult).count()
    return success_response(data={'records': data, 'total': count, 'status': 'db-backed', 'items': data})

