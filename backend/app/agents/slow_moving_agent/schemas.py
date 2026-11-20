from pydantic import BaseModel

class PromotionRecommendationCreate(BaseModel):
    product_id: int
    risk_source: str
    risk_level: str
    recommended_campaign: str
    expected_revenue: float
    expected_loss_prevented: float
    confidence_score: float
