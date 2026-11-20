from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

class UnifiedEventSchema(BaseModel):
    event_id: str = Field(..., description="Unique identifier for the event")
    device_id: str = Field(..., description="ID of the device emitting the event")
    api_key: Optional[str] = Field(None, description="Device API key or token for authentication")
    event_type: str = Field("UNKNOWN", description="Type of the event (e.g., SENSOR_READING, RFID_DETECTED)")
    source: str = Field("SIMULATED", description="Source of the event (SIMULATED, HTTP, MQTT, WEBSOCKET)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    payload: Dict[str, Any] = Field(default_factory=dict, description="Event specific payload")

class SensorEventSchema(UnifiedEventSchema):
    event_type: str = "SENSOR_READING"
    sensor_type: str
    value: float
    unit: str
    quality: str = "GOOD"
    warehouse_id: int = 1
    zone_id: Optional[str] = None
    rack_id: Optional[str] = None

class RFIDEventSchema(UnifiedEventSchema):
    event_type: str = "RFID_DETECTED"
    rfid_uid: str
    action: str = Field(..., description="ENTRY, EXIT, TAG_DETECTED, TAG_MOVED, TAG_LOST, TAG_REAPPEARED")
    product_id: Optional[int] = None
    warehouse_id: int = 1
    zone_id: Optional[str] = None
    rack_code: Optional[str] = None
    signal_strength: Optional[float] = None
    confidence: Optional[float] = None
