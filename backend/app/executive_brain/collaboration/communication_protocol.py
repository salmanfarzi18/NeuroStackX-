from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid

class MessagePayload(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)

class MACFMessage(BaseModel):
    """Structured message for the Multi-Agent Collaboration Framework."""
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str
    correlation_id: Optional[str] = None
    sender: str
    receiver: Optional[str] = None  # None indicates broadcast
    goal_id: Optional[str] = None
    task_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    priority: str = "NORMAL"
    message_type: str  # REQUEST, RESPONSE, EVENT, QUERY, NOTIFICATION, ESCALATION, etc.
    payload: Dict[str, Any] = Field(default_factory=dict)
    status: str = "SENT"
    trace_id: Optional[str] = None

class MessageTypes:
    REQUEST = "REQUEST"
    RESPONSE = "RESPONSE"
    EVENT = "EVENT"
    QUERY = "QUERY"
    NOTIFICATION = "NOTIFICATION"
    ESCALATION = "ESCALATION"
    APPROVAL_REQUEST = "APPROVAL_REQUEST"
    APPROVAL_RESPONSE = "APPROVAL_RESPONSE"
    ERROR = "ERROR"
    HEARTBEAT = "HEARTBEAT"
