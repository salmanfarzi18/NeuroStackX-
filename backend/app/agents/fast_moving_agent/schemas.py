from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class FastMovingAssessmentBase(BaseModel):
    product_id: int
    product_name: str
    current_stock: int
    sales_last_period: int
    sales_current_period: int
    growth_percentage: float
    sales_velocity: float
    forecasted_demand: int
    days_until_stockout: Optional[int]
    fast_moving_score: float
    priority_level: str
    recommended_order_quantity: int
    recommended_safety_stock: int
    estimated_lost_revenue: float
    recommended_procurement_priority: Optional[str]
    demand_momentum_score: Optional[float]
    status: str = "ACTIVE"

class FastMovingAssessmentCreate(FastMovingAssessmentBase):
    pass

class FastMovingAssessmentResponse(FastMovingAssessmentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class StockoutPredictionBase(BaseModel):
    product_id: int
    current_stock: int
    forecasted_daily_sales: float
    predicted_stockout_date: Optional[datetime]
    days_remaining: Optional[int]
    risk_level: str
    estimated_revenue_loss: float

class StockoutPredictionCreate(StockoutPredictionBase):
    pass

class StockoutPredictionResponse(StockoutPredictionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class FastMovingStatisticBase(BaseModel):
    fast_moving_products: int
    critical_products: int
    predicted_stockouts: int
    estimated_revenue_protected: float
    average_growth_rate: float

class FastMovingStatisticResponse(FastMovingStatisticBase):
    id: int
    date: datetime
    created_at: datetime

    class Config:
        from_attributes = True
