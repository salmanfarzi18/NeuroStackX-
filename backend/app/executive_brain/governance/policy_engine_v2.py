import uuid
from typing import Dict, Any, List
from app.core.database import SessionLocal
from app.models.eb_models import EBGovPolicy

class PolicyEngineV2:
    """Evaluates enterprise policies and manages policy storage."""

    @staticmethod
    def create_policy(name: str, category: str, rules: Dict[str, Any], description: str = "") -> str:
        policy_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            policy = EBGovPolicy(
                policy_id=policy_id,
                name=name,
                category=category,
                description=description,
                rules_json=str(rules)
            )
            db.add(policy)
            db.commit()
            return policy_id
        finally:
            db.close()

    @staticmethod
    def get_policies() -> List[Dict[str, Any]]:
        db = SessionLocal()
        try:
            policies = db.query(EBGovPolicy).filter_by(is_active=True).all()
            import ast
            return [{
                "policy_id": p.policy_id,
                "name": p.name,
                "category": p.category,
                "rules": ast.literal_eval(p.rules_json)
            } for p in policies]
        finally:
            db.close()

policy_engine_v2 = PolicyEngineV2()
