"""
Experience Replay
Allows the Executive Brain to search for past similar experiences.
"""
from typing import List
from sqlalchemy.orm import Session
from app.models.eb_models import EBLearningExperience

class ExperienceReplay:
    @staticmethod
    def search_past_experiences(db: Session, keyword: str, limit: int = 5) -> List[EBLearningExperience]:
        """
        Retrieves experiences matching the keyword in their business context.
        """
        # A simple simulated search using LIKE. In a production system this would use embeddings/vector search.
        search_pattern = f"%{keyword}%"
        return db.query(EBLearningExperience)\
                 .filter(EBLearningExperience.business_context_json.ilike(search_pattern))\
                 .order_by(EBLearningExperience.created_at.desc())\
                 .limit(limit)\
                 .all()

    @staticmethod
    def search_similar_failures(db: Session, keyword: str, limit: int = 5) -> List[EBLearningExperience]:
        search_pattern = f"%{keyword}%"
        return db.query(EBLearningExperience)\
                 .filter(EBLearningExperience.success == False)\
                 .filter(EBLearningExperience.business_context_json.ilike(search_pattern))\
                 .order_by(EBLearningExperience.created_at.desc())\
                 .limit(limit)\
                 .all()
