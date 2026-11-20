from pydantic import BaseModel

class CostRecommendationCreate(BaseModel):
    product_id: int
    supplier_id: int | None = None
    selected_supplier: str | None = None
    procurement_cost: float
    estimated_savings: float
    budget_status: str
    confidence_score: float
