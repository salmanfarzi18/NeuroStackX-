import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import IoTDevice, HardwareAlert
from app.iot.event_bus import EventBus

logger = logging.getLogger("iot_heartbeat_monitor")

# Timeout in seconds before a device is considered offline
HEARTBEAT_TIMEOUT_SECONDS = 30

def check_device_heartbeats(db: Session):
    """Scans all registered devices and transitions stale online devices to offline."""
    now = datetime.utcnow()
    cutoff_time = now - timedelta(seconds=HEARTBEAT_TIMEOUT_SECONDS)

    # Find devices that are marked 'Online' but haven't communicated since the cutoff time
    stale_devices = db.query(IoTDevice).filter(
        IoTDevice.status == "Online",
        (IoTDevice.last_communication < cutoff_time) | (IoTDevice.last_communication.is_(None))
    ).all()

    for device in stale_devices:
        logger.warning(f"Device {device.device_id} ({device.device_type}) missed heartbeat. Transitioning to Offline.")
        
        # Update device status
        device.status = "Offline"
        device.error_count += 1
        device.updated_at = now

        # Create a Hardware Alert
        alert_desc = f"Device {device.device_id} ({device.device_name}) failed to send heartbeats for over {HEARTBEAT_TIMEOUT_SECONDS}s. Uptime: {device.uptime}h."
        alert = HardwareAlert(
            device_id=device.device_id,
            alert_type="OFFLINE",
            severity="Critical",
            description=alert_desc,
            resolved=False,
            created_at=now
        )
        db.add(alert)
        
        # Publish to Event Bus
        EventBus.publish("ALERT", {
            "device_id": device.device_id,
            "alert_type": "OFFLINE",
            "severity": "Critical",
            "description": alert_desc,
            "timestamp": now.isoformat()
        })
        
        from app.models.models import SensorAnomaly
        anomaly = SensorAnomaly(
            type="DEVICE_OFFLINE",
            severity="CRITICAL",
            device_id=device.device_id,
            expected_range=f"Heartbeat < {HEARTBEAT_TIMEOUT_SECONDS}s",
            explanation=alert_desc,
            status="OPEN",
            created_at=now
        )
        db.add(anomaly)
        
    if stale_devices:
        db.commit()
        logger.info(f"Heartbeat monitor marked {len(stale_devices)} devices offline.")
    else:
        logger.debug("Heartbeat monitor: all active devices are within timeout limits.")
