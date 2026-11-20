from typing import Dict, List, Optional
import uuid
from datetime import datetime
from app.executive_brain.collaboration.messaging_engine import messaging_engine
from app.executive_brain.collaboration.communication_protocol import MACFMessage, MessageTypes

class MultiAgentHub:
    def __init__(self):
        self.active_agents: Dict[str, dict] = {}
        self.sessions: Dict[str, dict] = {}

    def register_agent(self, name: str, capabilities: List[str]):
        self.active_agents[name] = {
            "name": name,
            "capabilities": capabilities,
            "status": "IDLE",
            "registered_at": datetime.utcnow()
        }
        messaging_engine.register_agent(name)

    def deregister_agent(self, name: str):
        if name in self.active_agents:
            del self.active_agents[name]

    def start_collaboration_session(self, topic: str, goal_id: str) -> str:
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            "id": session_id,
            "topic": topic,
            "goal_id": goal_id,
            "participants": set(),
            "history": [],
            "status": "ACTIVE",
            "created_at": datetime.utcnow()
        }
        return session_id

    def add_participant(self, session_id: str, agent_name: str):
        if session_id in self.sessions and agent_name in self.active_agents:
            self.sessions[session_id]["participants"].add(agent_name)

    def get_session(self, session_id: str) -> Optional[dict]:
        return self.sessions.get(session_id)

    def log_message(self, session_id: str, message: MACFMessage):
        if session_id in self.sessions:
            self.sessions[session_id]["history"].append(message)

# Singleton
multi_agent_hub = MultiAgentHub()
