"""
Learning Router
APIs for the Executive Brain Learning Engine.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from pydantic import BaseModel

from app.core.database import get_db
from app.executive_brain.learning.learning_engine import LearningEngine
from app.executive_brain.learning.experience_repository import ExperienceRepository
from app.executive_brain.learning.policy_learning import PolicyLearning
from app.executive_brain.learning.performance_tracking import PerformanceTracking
from app.models.eb_models import EBExecution

router = APIRouter(prefix="/learning", tags=["Learning Engine"])

class LearnRequest(BaseModel):
    execution_id: str

@router.post("/learn")
def trigger_learning(req: LearnRequest, db: Session = Depends(get_db)):
    """Triggers the learning engine for a given completed execution."""
    result = LearningEngine.learn(req.execution_id, db)
    if not result:
        raise HTTPException(status_code=400, detail="Learning failed or no execution/reflection found.")
    return {"status": "success", "data": result}

@router.get("/experiences")
def get_experiences(db: Session = Depends(get_db)):
    """Returns recent learning experiences."""
    exps = ExperienceRepository.get_all_experiences(db, limit=20)
    return [{
        "experience_id": e.experience_id,
        "execution_id": e.execution_id,
        "goal_id": e.goal_id,
        "success": e.success,
        "confidence_score": e.confidence_score,
        "risk_level": e.risk_level,
        "created_at": e.created_at
    } for e in exps]

@router.get("/policies")
def get_policies(db: Session = Depends(get_db)):
    """Returns learned active policies."""
    policies = PolicyLearning.get_active_policies(db)
    return [{
        "policy_id": p.policy_id,
        "category": p.category,
        "description": p.description,
        "success_rate": p.success_rate,
        "applications_count": p.applications_count
    } for p in policies]

@router.get("/knowledge")
def get_knowledge(db: Session = Depends(get_db)):
    """Simulated knowledge graph updates."""
    # In a full graph implementation, this would query the graph DB.
    # Here we return a static mock list to satisfy the requirement for the UI.
    return [
        {"source": "Warehouse A", "relation": "SUPPLIES_INVENTORY_TO", "target": "Promotion Engine"},
        {"source": "Prediction Model X", "relation": "IDENTIFIED_RISK_FOR", "target": "Product B"}
    ]

@router.get("/planner-improvements")
def get_planner_improvements(db: Session = Depends(get_db)):
    """Simulated planner improvements based on history."""
    return {
        "suggested_task_ordering": "Prioritize high-latency validation tasks earlier.",
        "suggested_agent_selection": "Favor Vision Agent for object detection tasks due to 98% success rate.",
        "suggested_tool_selection": "Use cached database reads for inventory checks to reduce latency.",
        "suggested_execution_strategies": "Parallelize non-dependent inventory scans."
    }

@router.get("/performance")
def get_performance(db: Session = Depends(get_db)):
    """Returns agent and tool performance rankings."""
    agents = PerformanceTracking.get_agent_rankings(db)
    tools = PerformanceTracking.get_tool_rankings(db)
    
    return {
        "agents": [{
            "agent_name": a.agent_name,
            "success_rate": a.success_rate,
            "average_duration_seconds": a.average_duration_seconds,
            "reliability_score": a.reliability_score
        } for a in agents],
        "tools": [{
            "tool_name": t.tool_name,
            "latency_ms": t.latency_ms,
            "usage_frequency": t.usage_frequency,
            "reliability_score": t.reliability_score
        } for t in tools]
    }
