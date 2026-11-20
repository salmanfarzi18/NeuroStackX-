"""
Experience Repository
Handles CRUD for EBLearningExperience.
"""
from typing import List, Optional
import uuid
from sqlalchemy.orm import Session
from app.models.eb_models import EBLearningExperience

class ExperienceRepository:
    @staticmethod
    def store_experience(
        db: Session,
        execution_id: str,
        goal_id: str,
        plan_id: str,
        reflection_id: str,
        success: bool,
        confidence_score: float,
        risk_level: str,
        business_context_json: str
    ) -> EBLearningExperience:
        experience = EBLearningExperience(
            experience_id=str(uuid.uuid4()),
            execution_id=execution_id,
            goal_id=goal_id,
            plan_id=plan_id,
            reflection_id=reflection_id,
            success=success,
            confidence_score=confidence_score,
            risk_level=risk_level,
            business_context_json=business_context_json
        )
        db.add(experience)
        db.commit()
        db.refresh(experience)
        return experience

    @staticmethod
    def get_all_experiences(db: Session, limit: int = 50) -> List[EBLearningExperience]:
        return db.query(EBLearningExperience).order_by(EBLearningExperience.created_at.desc()).limit(limit).all()
