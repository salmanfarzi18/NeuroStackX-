from pydantic import BaseModel

class RiskAssessmentCreate(BaseModel):
    product_id: int
    risk_type: str
    risk_level: str
    risk_score: float
    mitigation_plan: str
    confidence_score: float
