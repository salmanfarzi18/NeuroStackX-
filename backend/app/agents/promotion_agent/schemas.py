from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class PromotionCampaignBase(BaseModel):
    product_id: int
    batch_id: Optional[int] = None
    campaign_name: str
    campaign_type: str
    discount_percentage: Optional[float] = None
    bundle_product_id: Optional[int] = None
    buy_quantity: Optional[int] = None
    free_quantity: Optional[int] = None
    start_date: datetime
    end_date: datetime
    estimated_revenue_recovery: float = 0.0
    estimated_waste_reduction: float = 0.0
    promotion_score: float = 0.0
    priority_level: str
    status: str = "ACTIVE"
    campaign_effectiveness: Optional[float] = None
    auto_generated: bool = True
    approval_status: str = "PENDING"

class PromotionCampaignCreate(PromotionCampaignBase):
    pass

class PromotionCampaignResponse(PromotionCampaignBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PromotionRecommendationBase(BaseModel):
    product_id: int
    batch_id: Optional[int] = None
    risk_source: str
    risk_level: str
    recommended_campaign: str
    expected_revenue: float = 0.0
    expected_loss_prevented: float = 0.0
    confidence_score: float = 1.0
    status: str = "PENDING"

class PromotionRecommendationCreate(PromotionRecommendationBase):
    pass

class PromotionRecommendationResponse(PromotionRecommendationBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class PromotionStatisticBase(BaseModel):
    date: datetime
    active_campaigns: int = 0
    completed_campaigns: int = 0
    estimated_recovery: float = 0.0
    estimated_loss_prevented: float = 0.0
    total_promotions_generated: int = 0

class PromotionStatisticResponse(PromotionStatisticBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class PromotionPerformanceBase(BaseModel):
    campaign_id: int
    product_id: int
    sales_before: int = 0
    sales_after: int = 0
    inventory_before: int = 0
    inventory_after: int = 0
    revenue_before: float = 0.0
    revenue_after: float = 0.0
    waste_before: float = 0.0
    waste_after: float = 0.0
    effectiveness_score: Optional[float] = None

class PromotionPerformanceCreate(PromotionPerformanceBase):
    pass

class PromotionPerformanceResponse(PromotionPerformanceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
