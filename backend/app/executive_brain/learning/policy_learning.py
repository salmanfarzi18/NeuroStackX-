"""
Policy Learning
Discovers and records business strategies and escalation rules from execution outcomes.
"""
import uuid
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.eb_models import EBPolicy

class PolicyLearning:
    @staticmethod
    def extract_and_store_policies(db: Session, execution_results: Dict[str, Any]) -> List[EBPolicy]:
        """
        Simulates extracting a policy from a successful or failed execution and storing it.
        """
        policies = []
        
        # Simulated extraction logic
        if execution_results.get("success", True):
            new_policy = EBPolicy(
                policy_id=str(uuid.uuid4()),
                category="strategy",
                description="Automatically discount expiring perishable items by 15% when shelf life < 3 days.",
                success_rate=1.0,
                applications_count=1
            )
            db.add(new_policy)
            policies.append(new_policy)
        else:
            new_policy = EBPolicy(
                policy_id=str(uuid.uuid4()),
                category="escalation",
                description="Require human manager approval when markdown loss exceeds $500.",
                success_rate=0.0,
                applications_count=1
            )
            db.add(new_policy)
            policies.append(new_policy)
            
        db.commit()
        for p in policies:
            db.refresh(p)
            
        return policies

    @staticmethod
    def get_active_policies(db: Session) -> List[EBPolicy]:
        return db.query(EBPolicy).filter(EBPolicy.is_active == True).all()
