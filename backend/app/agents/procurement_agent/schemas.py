from pydantic import BaseModel
from datetime import datetime

class ProcurementPlanCreate(BaseModel):
    product_id: int
    supplier_id: int | None = None
    quantity: int
    expected_cost: float
    expected_delivery_date: datetime | None = None
    priority: str = "Medium"
    procurement_risk: str = "Low"
    executive_decision_id: int | None = None
    explanation: str | None = None
    confidence_score: float = 1.0
    expected_savings: float = 0.0

class ProcurementPlanResponse(BaseModel):
    id: int
    product_id: int
    supplier_id: int | None = None
    quantity: int
    expected_cost: float
    expected_delivery_date: datetime | None = None
    priority: str
    procurement_risk: str
    executive_decision_id: int | None = None
    status: str
    explanation: str | None = None
    confidence_score: float
    expected_savings: float
    created_at: datetime
    product_name: str | None = None
    supplier_name: str | None = None

    class Config:
        from_attributes = True
