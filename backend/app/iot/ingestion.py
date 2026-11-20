import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import os
import logging
from app.models.models import IoTDevice, RFIDEvent, SensorReading, SensorAnomaly, HardwareAlert
from app.iot.schemas import SensorEventSchema, RFIDEventSchema, UnifiedEventSchema

logger = logging.getLogger("iot_ingestion")

# Simple in-memory deduplication cache: (device_id, rfid_uid, action) -> timestamp
_rfid_dedup_cache = {}
DEDUP_WINDOW_SECONDS = 5

class IngestionGateway:
    def __init__(self, db: Session):
        self.db = db

    def _log_security_audit(self, device_id: str, event_type: str, reason: str):
        logger.warning(f"SECURITY AUDIT: [CORRELATION_ID: SEC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}] "
                       f"Device: {device_id}, Event: {event_type}, Reason: {reason}")
        # Also create a HardwareAlert for visibility
        alert = HardwareAlert(
            device_id=device_id,
            alert_type="SECURITY_VIOLATION",
            severity="Critical",
            description=f"Event rejected: {reason} for event {event_type}"
        )
        self.db.add(alert)
        self.db.commit()

    def authenticate_device(self, device_id: str, api_key: Optional[str] = None) -> Optional[IoTDevice]:
        device = self.db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()
        if not device:
            self._log_security_audit(device_id, "UNKNOWN", "UNKNOWN_DEVICE")
            return None
            
        expected_key = os.environ.get("IOT_DEVICE_API_KEY", "dev-sim-key")
        
        if device.mode == "SIMULATION":
            # For development simulations, be lenient if key is missing or matches dev key
            if api_key and api_key != expected_key:
                self._log_security_audit(device_id, "UNKNOWN", "INVALID_TOKEN")
                return None
        else:
            # For real devices, strictly require correct API key
            if not api_key or api_key != expected_key:
                self._log_security_audit(device_id, "UNKNOWN", "INVALID_TOKEN")
                return None
                
        return device

    def authorize_device(self, device: IoTDevice, event: Any, expected_types: list) -> bool:
        if device.status not in ["Online", "Active", "HEALTHY"]:
            self._log_security_audit(device.device_id, event.event_type, "INACTIVE_DEVICE")
            return False
            
        if hasattr(event, "zone_id") and event.zone_id and device.warehouse_zone and event.zone_id != device.warehouse_zone:
            self._log_security_audit(device.device_id, event.event_type, "UNAUTHORIZED_ZONE")
            return False
            
        if device.device_type not in expected_types:
            self._log_security_audit(device.device_id, event.event_type, "INVALID_EVENT_TYPE")
            return False
            
        return True

    def ingest_sensor_event(self, event_data: Dict[str, Any]) -> Optional[SensorReading]:
        # 1. Validation
        try:
            event = SensorEventSchema(**event_data)
        except Exception as e:
            print(f"Sensor validation failed: {e}")
            return None

        # 2. Authentication
        device = self.authenticate_device(event.device_id, event.api_key)
        if not device:
            print(f"Authentication failed for device: {event.device_id}")
            return None
            
        # 3. Authorization
        expected_types = ["DHT22", "LOAD_CELL", "ESP32", "RASPI"]
        if not self.authorize_device(device, event, expected_types):
            print(f"Authorization failed for device: {event.device_id}")
            return None

        # 3. Data Quality & Severity (Basic)
        if event.quality not in ["GOOD", "SUSPECT", "INVALID", "MISSING"]:
            event.quality = "SUSPECT"
        if event.value is None or event.value < -1000 or event.value > 100000:
            event.quality = "INVALID"

        # 4. Save to DB
        reading = SensorReading(
            device_id=event.device_id,
            sensor_type=event.sensor_type,
            value=event.value,
            unit=event.unit,
            warehouse_id=event.warehouse_id,
            zone_id=event.zone_id,
            rack_id=event.rack_id,
            source=event.source,
            quality=event.quality,
            status="PROCESSED" if event.quality == "GOOD" else "REJECTED"
        )
        self.db.add(reading)
        self.db.commit()
        self.db.refresh(reading)
        
        # 5. Intelligence Analysis
        from app.iot.intelligence import IoTIntelligence
        intelligence = IoTIntelligence(self.db)
        intelligence.analyze_sensor_reading(reading)
        
        # 6. Publish to EventBus for WebSocket
        from app.iot.event_bus import EventBus
        EventBus.publish("SENSOR_READING", {
            "device_id": reading.device_id,
            "sensor_type": reading.sensor_type,
            "value": reading.value,
            "unit": reading.unit,
            "quality": reading.quality,
            "zone_id": reading.zone_id,
            "timestamp": reading.created_at.isoformat() if reading.created_at else datetime.utcnow().isoformat()
        })
        
        return reading

    def ingest_rfid_event(self, event_data: Dict[str, Any]) -> Optional[RFIDEvent]:
        # 1. Validation
        try:
            event = RFIDEventSchema(**event_data)
        except Exception as e:
            print(f"RFID validation failed: {e}")
            return None

        # 2. Authentication
        device = self.authenticate_device(event.device_id, event.api_key)
        if not device:
            print(f"Authentication failed for device: {event.device_id}")
            return None
            
        # 2b. Authorization
        expected_types = ["RFID_READER", "ESP32", "RASPI"]
        if not self.authorize_device(device, event, expected_types):
            print(f"Authorization failed for device: {event.device_id}")
            return None

        # 3. Deduplication
        dedup_key = (event.device_id, event.rfid_uid, event.action)
        now = datetime.utcnow()
        if dedup_key in _rfid_dedup_cache:
            last_seen = _rfid_dedup_cache[dedup_key]
            if (now - last_seen).total_seconds() < DEDUP_WINDOW_SECONDS:
                print(f"Duplicate RFID event dropped: {dedup_key}")
                return None
        _rfid_dedup_cache[dedup_key] = now

        # 4. Save to DB
        rfid_event = RFIDEvent(
            rfid_uid=event.rfid_uid,
            device_id=event.device_id,
            event_type=event.action,
            rack_code=event.rack_code,
            product_id=event.product_id,
            warehouse_id=event.warehouse_id,
            zone_id=event.zone_id,
            source=event.source,
            signal_strength=event.signal_strength,
            confidence=event.confidence
        )
        self.db.add(rfid_event)
        self.db.commit()
        self.db.refresh(rfid_event)
        
        # 5. Intelligence Analysis
        from app.iot.intelligence import IoTIntelligence
        intelligence = IoTIntelligence(self.db)
        intelligence.analyze_rfid_event(rfid_event)
        
        # 6. Publish to EventBus for WebSocket
        from app.iot.event_bus import EventBus
        
        # Get product name for UI if possible
        product_name = "Unknown"
        if rfid_event.product_id:
            from app.models.models import Product
            p = self.db.query(Product).filter(Product.id == rfid_event.product_id).first()
            if p:
                product_name = p.name

        EventBus.publish("RFID_SCAN", {
            "device_id": rfid_event.device_id,
            "rfid_uid": rfid_event.rfid_uid,
            "event_type": rfid_event.event_type,
            "rack_code": rfid_event.rack_code,
            "zone_id": rfid_event.zone_id,
            "product_name": product_name,
            "timestamp": rfid_event.created_at.isoformat() if rfid_event.created_at else datetime.utcnow().isoformat()
        })
        
        return rfid_event
