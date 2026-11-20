from pydantic import BaseModel, validator
from typing import Optional, List
from datetime import datetime

class BatchRegistrationRequest(BaseModel):
    product_id: int
    supplier_id: int
    barcode: str
    batch_number: str
    quantity: int
    manufacturing_date: datetime
    expiry_date: datetime

    @validator('quantity')
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError('Quantity must be greater than zero')
        return v

    @validator('expiry_date')
    def validate_expiry(cls, v, values):
        if 'manufacturing_date' in values and v <= values['manufacturing_date']:
            raise ValueError('Expiry date must be after manufacturing date')
        return v

class BatchResponse(BaseModel):
    id: int
    product_id: int
    supplier_id: int
    barcode: str
    batch_number: str
    quantity: int
    remaining_quantity: int
    manufacturing_date: datetime
    expiry_date: datetime
    received_date: datetime
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class BarcodeLookupRequest(BaseModel):
    barcode: str

class BarcodeLookupResponse(BaseModel):
    barcode: str
    product: str
    brand: str
    category: str
    weight: str

class RegistrationStats(BaseModel):
    total_batches: int
    active_batches: int
    expiring_soon: int
    critical_batches: int
