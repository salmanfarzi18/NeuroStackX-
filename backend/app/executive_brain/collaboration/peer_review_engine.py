import uuid
from typing import Dict, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBPeerReview

class PeerReviewEngine:
    """Enforces peer-review loops on critical recommendations."""

    @staticmethod
    def request_review(author: str, reviewer: str, content: Dict[str, Any]) -> str:
        review_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            review = EBPeerReview(
                review_id=review_id,
                author=author,
                reviewer=reviewer,
                content_json=str(content),
                status="PENDING"
            )
            db.add(review)
            db.commit()
            return review_id
        finally:
            db.close()

    @staticmethod
    def submit_feedback(review_id: str, feedback: Dict[str, Any], approved: bool):
        db = SessionLocal()
        try:
            review = db.query(EBPeerReview).filter_by(review_id=review_id).first()
            if review:
                review.status = "APPROVED" if approved else "REJECTED"
                review.feedback_json = str(feedback)
                db.commit()
        finally:
            db.close()

peer_review_engine = PeerReviewEngine()
