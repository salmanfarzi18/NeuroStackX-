from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

class WarehouseIncidentResponse(BaseModel):
    id: int
    incident_type: str
    severity: str
    product_id: Optional[int]
    product_name: Optional[str]
    description: str
    recommended_action: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class WarehouseDecisionResponse(BaseModel):
    id: int
    decision_type: str
    priority: str
    source_agent: str
    title: str
    description: str
    recommended_action: str
    status: str
    confidence: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class WarehouseHealthResponse(BaseModel):
    overall_score: float
    inventory_score: float
    expiry_score: float
    promotion_score: float
    vision_score: float
    demand_score: float
    procurement_score: float
    supplier_score: float

class WarehouseTimelineResponse(BaseModel):
    id: str
    event_type: str
    title: str
    description: str
    timestamp: str
    severity: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None

class WarehouseAgentRunResponse(BaseModel):
    id: int
    agent_name: str
    execution_status: str
    execution_time: float
    records_processed: int
    created_at: datetime

    class Config:
        from_attributes = True

class OrchestratorRunResponse(BaseModel):
    execution_status: str
    duration_seconds: float
    conflicts_resolved: int
    decisions_generated: int
    incidents_logged: int
    health: WarehouseHealthResponse
