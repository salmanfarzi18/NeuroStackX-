import uuid
from typing import List
from app.core.database import SessionLocal
from app.models.eb_models import EBTeam, EBTrustScore

class TeamBuilder:
    """Dynamically builds teams of AI agents based on goals and capabilities."""

    @staticmethod
    def build_team(goal_id: str, purpose: str, required_capabilities: List[str]) -> str:
        db = SessionLocal()
        try:
            # Query trust scores to find available reliable agents
            # Mocking capability matching for now since capabilities aren't in EBTrustScore
            # but we assume all agents in TrustScore table are registered.
            agents = db.query(EBTrustScore).order_by(EBTrustScore.trust_score.desc()).limit(len(required_capabilities) or 3).all()
            
            selected_members = [a.agent_name for a in agents]
            
            # If database is empty, fallback to default agents
            if not selected_members:
                selected_members = ["InventoryAgent", "FinanceAgent"]
            
            team_id = str(uuid.uuid4())
            team = EBTeam(
                team_id=team_id,
                goal_id=goal_id,
                purpose=purpose,
                members_json=str(selected_members),
                status="ACTIVE"
            )
            db.add(team)
            db.commit()
            return team_id
        finally:
            db.close()

    @staticmethod
    def get_team_members(team_id: str) -> List[str]:
        db = SessionLocal()
        try:
            team = db.query(EBTeam).filter_by(team_id=team_id).first()
            if team:
                import ast
                return ast.literal_eval(team.members_json)
            return []
        finally:
            db.close()

team_builder = TeamBuilder()
