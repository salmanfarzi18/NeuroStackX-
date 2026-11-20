from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class ExpiryAssessmentBase(BaseModel):
    batch_id: int
    product_id: int
    batch_number: str
    expiry_date: datetime
    remaining_quantity: int
    days_remaining: int
    risk_score: float
    risk_level: str
    priority_level: str
    estimated_loss: float
    estimated_recovery_value: float
    recommendation: Optional[str] = None
    action_required: str
    status: str

class ExpiryAssessmentResponse(ExpiryAssessmentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ExpiryAlertResponse(BaseModel):
    id: int
    assessment_id: int
    alert_type: str
    message: str
    is_sent: bool
    sent_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ExpiryStatisticResponse(BaseModel):
    id: int
    date: datetime
    total_batches: int
    active_batches: int
    expiring_batches: int
    critical_batches: int
    emergency_batches: int
    expired_batches: int
    estimated_loss: float
    estimated_recovery: float
    created_at: datetime

    class Config:
        from_attributes = True

class RunAssessmentResponse(BaseModel):
    message: str
    scanned_batches: int
    assessments_generated: int
    alerts_generated: int
