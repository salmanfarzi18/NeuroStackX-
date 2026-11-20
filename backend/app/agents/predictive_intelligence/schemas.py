from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Dict, Any

class PredictionResultSchema(BaseModel):
    id: int
    prediction_type: str
    target_entity_id: str
    prediction_date: datetime
    predicted_value: float
    confidence_score: float
    risk_level: str
    explainability: str
    created_at: datetime

    class Config:
        from_attributes = True

class SupplierPredictionSchema(BaseModel):
    id: int
    supplier_id: int
    delay_probability: float
    reliability_score: float
    avg_lead_time_days: float
    late_delivery_risk: str
    performance_score: float
    created_at: datetime
    supplier_name: Optional[str] = None

    class Config:
        from_attributes = True

class InventoryPredictionSchema(BaseModel):
    id: int
    product_id: int
    predicted_stockout_date: Optional[datetime] = None
    predicted_reorder_date: Optional[datetime] = None
    future_inventory_qty: int
    future_inventory_value: float
    recommended_order_qty: int
    recommended_safety_stock: int
    created_at: datetime
    product_name: Optional[str] = None
    sku: Optional[str] = None

    class Config:
        from_attributes = True

class FinancialPredictionSchema(BaseModel):
    id: int
    target_date: datetime
    predicted_revenue: float
    predicted_expenses: float
    predicted_gross_profit: float
    predicted_net_profit: float
    predicted_inventory_value: float
    predicted_cash_flow: float
    created_at: datetime

    class Config:
        from_attributes = True

class PromotionPredictionSchema(BaseModel):
    id: int
    product_id: int
    predicted_success_rate: float
    predicted_sales_increase_pct: float
    predicted_revenue_impact: float
    predicted_roi: float
    predicted_inventory_reduction_qty: int
    confidence_score: float
    created_at: datetime
    product_name: Optional[str] = None

    class Config:
        from_attributes = True

class ExpiryPredictionSchema(BaseModel):
    id: int
    product_id: int
    predicted_expired_qty: int
    predicted_expired_value: float
    waste_probability: float
    recommended_clearance_date: Optional[datetime] = None
    recommended_discount_pct: float
    created_at: datetime
    product_name: Optional[str] = None

    class Config:
        from_attributes = True

class WarehousePredictionSchema(BaseModel):
    id: int
    target_date: datetime
    predicted_rack_utilization_pct: float
    predicted_warehouse_capacity_pct: float
    predicted_zone_congestion: str # JSON
    predicted_space_needed_units: int
    predicted_future_storage_needs: str
    predicted_worker_load: float
    created_at: datetime

    class Config:
        from_attributes = True

class WhatIfRequestSchema(BaseModel):
    scenario_name: str
    supplier_delay_days: Optional[int] = 0
    demand_increase_pct: Optional[float] = 0.0
    promotion_cancelled: Optional[bool] = False
    capacity_reduction_pct: Optional[float] = 0.0
    temperature_increase_c: Optional[float] = 0.0
    replenishment_orders: Optional[List[Dict[str, Any]]] = []
    relocation_moves: Optional[List[Dict[str, Any]]] = []

class WhatIfResponseSchema(BaseModel):
    id: int
    scenario_name: str
    input_parameters: Dict[str, Any]
    predicted_revenue_impact: float
    predicted_cash_flow_impact: float
    predicted_stockout_risk_products: List[Dict[str, Any]]
    recommendations: str
    created_at: datetime

class FeedbackRequestSchema(BaseModel):
    prediction_id: int
    is_accurate: bool
    actual_value: float
    user_comments: Optional[str] = None
