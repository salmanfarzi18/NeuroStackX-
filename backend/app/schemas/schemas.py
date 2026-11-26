from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any, Annotated, Literal
from datetime import datetime
from decimal import Decimal

# ==================== Token Schemas ====================
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

# ==================== User Schemas ====================
class UserBase(BaseModel):
    username: str
    email: EmailStr
    role: str = "staff"

class UserCreate(UserBase):
    role: Literal["admin", "manager", "staff"] = "staff"
    password: str = Field(min_length=12, max_length=72)

class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Annotated[str, Field(min_length=12, max_length=72)] | None = None
    role: Literal["admin", "manager", "staff"] | None = None

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ==================== Supplier Schemas ====================
class SupplierBase(BaseModel):
    name: str
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class SupplierCreate(SupplierBase):
    pass

class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class SupplierResponse(SupplierBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ==================== Product Schemas ====================
class ProductBase(BaseModel):
    name: str
    sku: str
    description: Optional[str] = None
    category: Optional[str] = "General"
    price: Decimal
    supplier_id: Optional[int] = None

class ProductCreate(ProductBase):
    reorder_point: Optional[int] = 10
    initial_stock: Optional[int] = 0

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[Decimal] = None
    supplier_id: Optional[int] = None

class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    supplier: Optional[SupplierResponse] = None

    class Config:
        from_attributes = True

# ==================== Inventory Schemas ====================
class InventoryBase(BaseModel):
    product_id: int
    quantity_on_hand: int
    reorder_point: int

class InventoryUpdate(BaseModel):
    quantity_on_hand: Annotated[int, Field(ge=0, le=2_000_000_000)] | None = None
    reorder_point: Annotated[int, Field(ge=0, le=2_000_000_000)] | None = None

class InventoryAdjustment(BaseModel):
    quantity_change: int = Field(ge=-1_000_000, le=1_000_000)

class InventoryResponse(InventoryBase):
    id: int
    last_updated: datetime
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True

# ==================== Sale Schemas ====================
class SaleBase(BaseModel):
    product_id: int
    quantity: int

class SaleCreate(SaleBase):
    quantity: int = Field(ge=1, le=2_000_000_000)

class SaleResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    sale_date: datetime
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True

# ==================== Expense Schemas ====================
class ExpenseBase(BaseModel):
    category: str
    amount: Decimal
    expense_date: Optional[datetime] = None
    description: Optional[str] = None

class ExpenseCreate(ExpenseBase):
    pass

class ExpenseResponse(ExpenseBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ==================== AI-READY SCHEMAS ====================

class ForecastBase(BaseModel):
    product_id: int
    forecast_date: datetime
    forecasted_quantity: int
    confidence_score: float
    agent_id: str

class ForecastResponse(ForecastBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class RecommendationBase(BaseModel):
    product_id: Optional[int] = None
    type: str
    title: str
    description: str
    action_status: str
    impact_score: float
    agent_id: str

class RecommendationUpdate(BaseModel):
    action_status: str # approved, dismissed

class RecommendationResponse(RecommendationBase):
    id: int
    created_at: datetime
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True

class AgentDecisionBase(BaseModel):
    decision_type: str
    summary: str
    raw_payload: Optional[str] = None
    status: str

class AgentDecisionUpdate(BaseModel):
    status: str # executed, rejected
    approved_by_id: Optional[int] = None

class AgentDecisionResponse(AgentDecisionBase):
    id: int
    approved_by_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
