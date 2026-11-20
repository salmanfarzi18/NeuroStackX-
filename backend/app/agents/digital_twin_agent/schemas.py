from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any

class ProductShortSchema(BaseModel):
    id: int
    name: str
    sku: str

    class Config:
        from_attributes = True

class ProductBatchShortSchema(BaseModel):
    id: int
    batch_number: str
    expiry_date: datetime

    class Config:
        from_attributes = True

class RackProductDetailSchema(BaseModel):
    id: int
    rack_id: int
    product_id: int
    batch_id: Optional[int] = None
    quantity: int
    product: Optional[ProductShortSchema] = None
    batch: Optional[ProductBatchShortSchema] = None

    class Config:
        from_attributes = True

class ExpiryRiskShortSchema(BaseModel):
    product_name: str
    batch_number: str
    days_remaining: int
    risk_level: str

    class Config:
        from_attributes = True

class WarehouseRackSchema(BaseModel):
    id: int
    rack_code: str
    rack_name: str
    zone: str
    capacity: int
    current_utilization: int
    utilization_percentage: float
    health_score: float
    status: str
    products: Optional[List[RackProductDetailSchema]] = []
    expiry_risks: Optional[List[ExpiryRiskShortSchema]] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class RackProductSchema(BaseModel):
    id: int
    rack_id: int
    product_id: int
    batch_id: Optional[int] = None
    quantity: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class WarehouseZoneSchema(BaseModel):
    id: int
    zone_name: str
    zone_type: str
    capacity: int
    utilization: int
    utilization_percentage: float
    health_score: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class DigitalTwinEventSchema(BaseModel):
    id: int
    event_type: str
    description: str
    severity: str
    rack_id: Optional[int] = None
    product_id: Optional[int] = None
    zone_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

class WarehouseHealthStatisticsSchema(BaseModel):
    id: int
    date: datetime
    warehouse_health_score: float
    inventory_accuracy: float
    rack_utilization: float
    zone_utilization: float
    space_efficiency: float
    picking_efficiency: float
    cost_impact: float
    optimization_savings: float
    created_at: datetime

    class Config:
        from_attributes = True

class RunSimulationResponse(BaseModel):
    scenario: str
    business_impact: str
    cost_impact: float
    space_impact: float
    operational_impact: str

class OptimizationRecommendationSchema(BaseModel):
    type: str
    product_id: Optional[int] = None
    product_name: Optional[str] = None
    from_rack: Optional[str] = None
    to_rack: Optional[str] = None
    reason: str
    savings: float

class PredictiveUtilizationResponse(BaseModel):
    racks: Dict[str, List[float]]
    zones: Dict[str, List[float]]
    growth_trend: str

class DigitalTwinDashboardResponse(BaseModel):
    health: Dict[str, Any]
    efficiency: float
    racks: List[WarehouseRackSchema]
    zones: List[WarehouseZoneSchema]
    events: List[DigitalTwinEventSchema]
    optimizations: List[OptimizationRecommendationSchema]
    predictions: PredictiveUtilizationResponse
    statistics: List[WarehouseHealthStatisticsSchema]
