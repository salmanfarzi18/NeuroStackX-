from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from pydantic import BaseModel
import json

from app.core.database import get_db
from app.models.eb_models import EBReflection, EBAlternative, EBRisk, EBValidation
from .reflection.engine import ReflectionEngine

router = APIRouter(prefix="/api/v1/executive-brain", tags=["reflection"])

class ReflectRequest(BaseModel):
    execution_id: str

@router.post("/reflection", status_code=status.HTTP_201_CREATED)
def trigger_reflection(request: ReflectRequest, db: Session = Depends(get_db)):
    """Triggers the Reflection Engine on a completed execution."""
    reflection_id = ReflectionEngine.reflect(request.execution_id, db)
    if not reflection_id:
        raise HTTPException(status_code=404, detail="Execution not found or reflection failed.")
    return {"message": "Reflection completed", "reflection_id": reflection_id}

@router.get("/reflection/{execution_id}")
def get_reflection(execution_id: str, db: Session = Depends(get_db)):
    """Retrieves full reflection data for an execution."""
    reflection = db.query(EBReflection).filter(EBReflection.execution_id == execution_id).first()
    if not reflection:
        raise HTTPException(status_code=404, detail="Reflection not found")
        
    alternatives = db.query(EBAlternative).filter(EBAlternative.reflection_id == reflection.reflection_id).all()
    risks = db.query(EBRisk).filter(EBRisk.reflection_id == reflection.reflection_id).all()
    validations = db.query(EBValidation).filter(EBValidation.reflection_id == reflection.reflection_id).all()
    
    return {
        "reflection_id": reflection.reflection_id,
        "execution_id": reflection.execution_id,
        "status": reflection.status,
        "overall_confidence": reflection.overall_confidence,
        "overall_risk_level": reflection.overall_risk_level,
        "executive_summary": reflection.executive_summary,
        "decision_approved": reflection.decision_approved,
        "self_critique": json.loads(reflection.self_critique_json or "{}"),
        "cross_verification": json.loads(reflection.cross_verification_json or "{}"),
        "alternatives": [
            {
                "rank": a.rank,
                "title": a.title,
                "description": a.description,
                "cost": a.cost,
                "risk": a.risk,
                "expected_benefit": a.expected_benefit,
                "confidence": a.confidence
            } for a in alternatives
        ],
        "risks": [
            {
                "category": r.category,
                "severity": r.severity,
                "description": r.description,
                "mitigation_strategy": r.mitigation_strategy
            } for r in risks
        ],
        "validations": [
            {
                "validator": v.validator_name,
                "passed": v.passed,
                "details": v.details
            } for v in validations
        ]
    }

@router.get("/confidence/{execution_id}")
def get_confidence(execution_id: str, db: Session = Depends(get_db)):
    """Retrieves just the confidence data."""
    reflection = db.query(EBReflection).filter(EBReflection.execution_id == execution_id).first()
    if not reflection:
        raise HTTPException(status_code=404, detail="Reflection not found")
    return {
        "overall_confidence": reflection.overall_confidence,
        "risk_level": reflection.overall_risk_level
    }

@router.get("/risk/{execution_id}")
def get_risk(execution_id: str, db: Session = Depends(get_db)):
    """Retrieves just the risk data."""
    reflection = db.query(EBReflection).filter(EBReflection.execution_id == execution_id).first()
    if not reflection:
        raise HTTPException(status_code=404, detail="Reflection not found")
        
    risks = db.query(EBRisk).filter(EBRisk.reflection_id == reflection.reflection_id).all()
    return {
        "overall_risk_level": reflection.overall_risk_level,
        "risks": [
            {
                "category": r.category,
                "severity": r.severity,
                "description": r.description,
                "mitigation_strategy": r.mitigation_strategy
            } for r in risks
        ]
    }
