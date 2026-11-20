from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class ExecutiveDecisionResponse(BaseModel):
    id: int
    product_id: int
    decision_type: str
    final_decision: str
    decision_reason: str
    executive_score: float
    confidence_score: float
    priority: str
    status: str
    agent_findings: Optional[str] = None
    conflicts_detected: Optional[str] = None
    risk_level: Optional[str] = None
    requires_approval: Optional[bool] = False
    product_name: Optional[str] = None
    product_sku: Optional[str] = None
    rack_location: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ExecutiveDecisionStatusUpdate(BaseModel):
    status: str  # Pending, Approved, Rejected, Executed

class ExecutiveConflictResponse(BaseModel):
    id: int
    product_id: int
    conflict_type: str
    agents_involved: str
    conflict_description: str
    resolution: str
    resolution_confidence: float
    created_at: datetime

    class Config:
        from_attributes = True

class ExecutiveSimulationResponse(BaseModel):
    id: int
    product_id: int
    scenario_name: str
    expected_revenue: float
    expected_cost: float
    risk_level: str
    inventory_health: float
    recommendation: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class ExecutiveKnowledgeBaseResponse(BaseModel):
    id: int
    decision_id: int
    outcome: Optional[str]
    success_score: float
    business_impact: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class ExecutiveRunResponse(BaseModel):
    summary: dict
    decisions: List[ExecutiveDecisionResponse]
    conflicts: List[ExecutiveConflictResponse]
    simulations: List[ExecutiveSimulationResponse]
