import uuid
from typing import List, Dict, Any
from datetime import datetime
from app.core.database import SessionLocal
from app.models.eb_models import EBVote

class VotingEngine:
    """Collects and tallies votes from teams."""

    @staticmethod
    def start_vote(goal_id: str, issue_description: str, options: List[str], voting_type: str = "MAJORITY") -> str:
        vote_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            vote = EBVote(
                vote_id=vote_id,
                goal_id=goal_id,
                issue_description=issue_description,
                voting_type=voting_type,
                options_json=str(options),
                status="OPEN"
            )
            db.add(vote)
            db.commit()
            return vote_id
        finally:
            db.close()

    @staticmethod
    def record_votes(vote_id: str, results: Dict[str, Any], winner: str):
        db = SessionLocal()
        try:
            vote = db.query(EBVote).filter_by(vote_id=vote_id).first()
            if vote:
                vote.status = "CLOSED"
                vote.results_json = str(results)
                vote.winner = winner
                vote.closed_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()

voting_engine = VotingEngine()
