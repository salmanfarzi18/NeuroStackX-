import logging
from sqlalchemy.orm import Session
from app.models.models import SensorReading, RFIDEvent, IoTDeviceHealthLog, EnvironmentLog, HardwareAlert

logger = logging.getLogger("iot_diagnostics")

# Max rows to retain in log tables
MAX_LOG_RECORDS = 1000

def cap_database_tables(db: Session):
    """Prunes old log records in sensor, rfid, and health tables to limit SQLite database growth."""
    try:
        # 1. Sensor Readings
        sensor_count = db.query(SensorReading).count()
        if sensor_count > MAX_LOG_RECORDS:
            excess = sensor_count - MAX_LOG_RECORDS
            # Find the ID of the threshold row
            threshold_id_sub = db.query(SensorReading.id).order_by(SensorReading.id.asc()).limit(excess).all()
            threshold_ids = [r[0] for r in threshold_id_sub]
            db.query(SensorReading).filter(SensorReading.id.in_(threshold_ids)).delete(synchronize_session=False)
            logger.info(f"Capped sensor_readings: pruned {excess} old records.")

        # 2. RFID Events
        rfid_count = db.query(RFIDEvent).count()
        if rfid_count > MAX_LOG_RECORDS:
            excess = rfid_count - MAX_LOG_RECORDS
            threshold_id_sub = db.query(RFIDEvent.id).order_by(RFIDEvent.id.asc()).limit(excess).all()
            threshold_ids = [r[0] for r in threshold_id_sub]
            db.query(RFIDEvent).filter(RFIDEvent.id.in_(threshold_ids)).delete(synchronize_session=False)
            logger.info(f"Capped rfid_events: pruned {excess} old records.")

        # 3. Device Health logs
        health_count = db.query(IoTDeviceHealthLog).count()
        if health_count > MAX_LOG_RECORDS:
            excess = health_count - MAX_LOG_RECORDS
            threshold_id_sub = db.query(IoTDeviceHealthLog.id).order_by(IoTDeviceHealthLog.id.asc()).limit(excess).all()
            threshold_ids = [r[0] for r in threshold_id_sub]
            db.query(IoTDeviceHealthLog).filter(IoTDeviceHealthLog.id.in_(threshold_ids)).delete(synchronize_session=False)
            logger.info(f"Capped device_health: pruned {excess} old records.")

        # 4. Environment logs
        env_count = db.query(EnvironmentLog).count()
        if env_count > MAX_LOG_RECORDS:
            excess = env_count - MAX_LOG_RECORDS
            threshold_id_sub = db.query(EnvironmentLog.id).order_by(EnvironmentLog.id.asc()).limit(excess).all()
            threshold_ids = [r[0] for r in threshold_id_sub]
            db.query(EnvironmentLog).filter(EnvironmentLog.id.in_(threshold_ids)).delete(synchronize_session=False)
            logger.info(f"Capped environment_logs: pruned {excess} old records.")

        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Error capping database tables: {e}")

def resolve_hardware_alert(db: Session, alert_id: int) -> bool:
    """Marks a hardware alert as resolved."""
    alert = db.query(HardwareAlert).filter(HardwareAlert.id == alert_id).first()
    if not alert:
        return False
    from datetime import datetime
    alert.resolved = True
    alert.resolved_at = datetime.utcnow()
    db.commit()
    logger.info(f"Resolved hardware alert: {alert_id}")
    return True
