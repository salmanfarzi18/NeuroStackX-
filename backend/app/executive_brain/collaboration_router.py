from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db

from app.executive_brain.collaboration.multi_agent_hub import multi_agent_hub
from app.executive_brain.collaboration.communication_protocol import MACFMessage, MessageTypes
from app.executive_brain.collaboration.delegation_engine import delegation_engine
from app.executive_brain.collaboration.voting_engine import voting_engine
from app.executive_brain.collaboration.peer_review_engine import peer_review_engine
from app.executive_brain.collaboration.team_builder import team_builder
from app.executive_brain.collaboration.reputation_engine import reputation_engine
from app.executive_brain.event_bus_integration import EBEventBus
from app.models.eb_models import EBConversation, EBCollaborationHistory, EBTrustScore, EBTeam

router = APIRouter(prefix="/api/v1/executive-brain", tags=["MACF Collaboration"])

class StartSessionReq(BaseModel):
    topic: str
    goal_id: str

class DelegateReq(BaseModel):
    delegator: str
    delegatee: str
    parent_task_id: str
    payload: Dict[str, Any]

class VoteReq(BaseModel):
    goal_id: str
    issue_description: str
    options: List[str]
    voting_type: str = "MAJORITY"

class ReviewReq(BaseModel):
    author: str
    reviewer: str
    content: Dict[str, Any]


@router.post("/collaboration/start")
def start_collaboration(req: StartSessionReq, db: Session = Depends(get_db)):
    session_id = multi_agent_hub.start_collaboration_session(req.topic, req.goal_id)
    EBEventBus.publish_collaboration_started(session_id, req.topic)
    return {"conversation_id": session_id, "topic": req.topic}


@router.post("/message")
async def send_message(msg: MACFMessage, db: Session = Depends(get_db)):
    # Simulating message processing for HTTP, typically would use messaging_engine
    multi_agent_hub.log_message(msg.conversation_id, msg)
    EBEventBus.publish_message_sent(msg.message_id, msg.sender, msg.receiver or "BROADCAST", msg.message_type)
    return {"status": "accepted", "message_id": msg.message_id}


@router.post("/delegate")
def delegate_task(req: DelegateReq, db: Session = Depends(get_db)):
    delegation_id = delegation_engine.delegate_task(
        req.delegator, req.delegatee, req.parent_task_id, req.payload
    )
    EBEventBus.publish_delegation_created(delegation_id, req.delegator, req.delegatee)
    return {"delegation_id": delegation_id, "status": "PENDING"}


@router.post("/vote")
def start_vote(req: VoteReq, db: Session = Depends(get_db)):
    vote_id = voting_engine.start_vote(req.goal_id, req.issue_description, req.options, req.voting_type)
    EBEventBus.publish_vote_started(vote_id, req.issue_description)
    return {"vote_id": vote_id, "status": "OPEN"}


@router.post("/review")
def request_review(req: ReviewReq, db: Session = Depends(get_db)):
    review_id = peer_review_engine.request_review(req.author, req.reviewer, req.content)
    EBEventBus.publish_peer_review_started(review_id, req.author, req.reviewer)
    return {"review_id": review_id, "status": "PENDING"}


@router.get("/team/{goal_id}")
def get_team(goal_id: str, db: Session = Depends(get_db)):
    team = db.query(EBTeam).filter_by(goal_id=goal_id, status="ACTIVE").first()
    if not team:
        return {"goal_id": goal_id, "members": []}
    import ast
    return {"team_id": team.team_id, "members": ast.literal_eval(team.members_json)}


@router.get("/conversation/{id}")
def get_conversation(id: str, db: Session = Depends(get_db)):
    session = multi_agent_hub.get_session(id)
    if not session:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return session


@router.get("/trust")
def get_trust_scores(db: Session = Depends(get_db)):
    scores = db.query(EBTrustScore).all()
    return [{"agent_name": s.agent_name, "score": s.trust_score} for s in scores]


@router.get("/collaboration/history")
def get_history(db: Session = Depends(get_db)):
    history = db.query(EBCollaborationHistory).order_by(EBCollaborationHistory.created_at.desc()).limit(20).all()
    return [
        {
            "history_id": h.history_id,
            "goal_id": h.goal_id,
            "summary": h.summary,
            "created_at": h.created_at
        } for h in history
    ]
