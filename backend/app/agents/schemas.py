from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class AgentFinding(BaseModel):
    agent_name: str
    decision_type: str
    decision: str
    priority: str
    confidence: float
    reason: str
    evidence: Dict[str, Any]
    affected_products: List[int]
    estimated_cost: float
    estimated_benefit: float
    risk_level: str
    recommended_action: str
    requires_approval: bool
    timestamp: str
