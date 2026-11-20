import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import IoTDevice

logger = logging.getLogger("iot_device_registry")

def register_device(db: Session, device_data: dict) -> IoTDevice:
    """Registers a new IoT device in the database."""
    # Ensure uniqueness of device_id and mac_address
    existing = db.query(IoTDevice).filter(
        (IoTDevice.device_id == device_data.get("device_id")) | 
        (IoTDevice.mac_address == device_data.get("mac_address"))
    ).first()
    if existing:
        logger.warning(f"Device already registered with ID: {device_data.get('device_id')} or MAC: {device_data.get('mac_address')}")
        return existing

    device = IoTDevice(
        device_id=device_data.get("device_id"),
        device_name=device_data.get("device_name"),
        device_type=device_data.get("device_type"),
        mode=device_data.get("mode", "SIMULATION"),
        status=device_data.get("status", "Offline"),
        firmware_version=device_data.get("firmware_version", "1.0.0"),
        signal_strength=device_data.get("signal_strength", -50.0),
        battery_level=device_data.get("battery_level", 100.0),
        warehouse_zone=device_data.get("warehouse_zone"),
        rack_code=device_data.get("rack_code"),
        mac_address=device_data.get("mac_address"),
        ip_address=device_data.get("ip_address", "127.0.0.1"),
        last_heartbeat=datetime.utcnow() if device_data.get("status") == "Online" else None,
        last_communication=datetime.utcnow() if device_data.get("status") == "Online" else None,
        uptime=0.0
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    logger.info(f"Registered IoT Device: {device.device_id} ({device.device_type})")
    return device

def get_device(db: Session, device_id: str) -> IoTDevice:
    """Retrieves an IoT device by its device_id."""
    return db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()

def get_devices(db: Session, skip: int = 0, limit: int = 100) -> list[IoTDevice]:
    """Retrieves all registered IoT devices."""
    return db.query(IoTDevice).offset(skip).limit(limit).all()

def update_device(db: Session, device_id: str, update_data: dict) -> IoTDevice:
    """Updates an existing IoT device's properties."""
    device = get_device(db, device_id)
    if not device:
        logger.error(f"Device not found for update: {device_id}")
        return None
    
    for key, value in update_data.items():
        if hasattr(device, key):
            setattr(device, key, value)
    
    device.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(device)
    return device

def delete_device(db: Session, device_id: str) -> bool:
    """Deletes an IoT device from the registry."""
    device = get_device(db, device_id)
    if not device:
        return False
    db.delete(device)
    db.commit()
    return True

def record_device_activity(db: Session, device_id: str, status: str = "Online", error_occured: bool = False):
    """Updates heartbeat and communication timestamp for a device."""
    device = get_device(db, device_id)
    if not device:
        return
    
    now = datetime.utcnow()
    device.last_communication = now
    if status == "Online":
        device.last_heartbeat = now
        device.status = "Online"
    
    if error_occured:
        device.error_count += 1
    
    db.commit()
