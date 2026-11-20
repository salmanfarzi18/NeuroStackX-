from pydantic import BaseModel
from datetime import datetime

class InventoryRecommendationCreate(BaseModel):
    product_id: int
    current_stock: int
    forecast_demand: int
    safety_stock: int
    recommended_order_quantity: int
    inventory_health_score: float
    confidence_score: float
