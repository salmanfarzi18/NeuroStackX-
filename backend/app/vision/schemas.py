from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class TrainStatusResponse(BaseModel):
    status: str
    message: str
    training_date: Optional[datetime] = None
    dataset_size: Optional[int] = None
    class_count: Optional[int] = None

class DetectionResponse(BaseModel):
    product_name: str
    count: int
    confidence: float
    bbox: Optional[List[float]] = None
    category: Optional[str] = None
    current_stock: Optional[int] = None
    batch: Optional[str] = None
    expiry: Optional[str] = None
    supplier: Optional[str] = None
    status: Optional[str] = None
    yolo_label: Optional[str] = None
    yolo_confidence: Optional[float] = None
    yolo_threshold: Optional[float] = None
    reason: Optional[str] = None

class ScanResponse(BaseModel):
    detections: List[DetectionResponse]
    image_path: Optional[str] = None
    timestamp: datetime
    total_objects: int = 0
    unknown_objects: int = 0

class VisionDetectionSchema(BaseModel):
    id: int
    product_name: str
    detected_count: int
    confidence: float
    source: str
    image_path: Optional[str]
    detected_at: datetime

    class Config:
        from_attributes = True

class VisionAuditSchema(BaseModel):
    id: int
    product_id: Optional[int]
    product_name: str
    database_quantity: int
    detected_quantity: int
    difference: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class VisionStatusResponse(BaseModel):
    model_loaded: bool
    camera_connected: bool
    last_detection: Optional[datetime] = None
    training_date: Optional[datetime] = None
    dataset_size: int

class VisionStatisticsResponse(BaseModel):
    total_detections: int
    products_detected: int
    inventory_matches: int
    inventory_mismatches: int
    detection_accuracy: float
    detection_trends: List[dict] = []
    product_frequency: List[dict] = []
    mismatch_trends: List[dict] = []

class VisionCaptureRequest(BaseModel):
    image_data: str = Field(min_length=32, max_length=6_000_000)
