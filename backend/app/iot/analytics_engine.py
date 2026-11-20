import logging
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    IoTDevice, RFIDEvent, SensorReading, 
    IoTDeviceHealthLog, HardwareAlert, IoTStatistic
)

logger = logging.getLogger("iot_analytics_engine")

def compute_iot_statistics(db: Session) -> IoTStatistic:
    """Aggregates active metrics from all IoT tables and creates a statistical snapshot."""
    try:
        now = datetime.utcnow()
        one_hour_ago = now - timedelta(hours=1)

        # 1. Scans per hour (RFID Scans in last hour)
        scans_count = db.query(RFIDEvent).filter(
            RFIDEvent.created_at >= one_hour_ago
        ).count()

        # 2. Average device uptime
        uptime_avg = db.query(func.avg(IoTDevice.uptime)).scalar() or 0.0

        # 3. Average network latency
        latency_avg = db.query(func.avg(IoTDeviceHealthLog.latency)).scalar() or 0.0

        # 4. Total packets count
        packets_sum = db.query(func.sum(IoTDeviceHealthLog.packet_count)).scalar() or 0

        # 5. Total events count (sum of RFID scans + Sensor Readings)
        total_rfid = db.query(RFIDEvent).count()
        total_readings = db.query(SensorReading).count()
        total_events = total_rfid + total_readings

        # 6. Active alerts count
        active_alerts = db.query(HardwareAlert).filter(
            HardwareAlert.resolved == False
        ).count()

        # Create new statistics snapshot
        stat_snapshot = IoTStatistic(
            date=now,
            scans_per_hour=int(scans_count),
            avg_device_uptime=round(float(uptime_avg), 2),
            avg_network_latency=round(float(latency_avg), 2),
            total_packets_count=int(packets_sum),
            total_events_count=int(total_events),
            active_alerts_count=int(active_alerts)
        )
        
        db.add(stat_snapshot)
        db.commit()
        db.refresh(stat_snapshot)

        logger.info(f"Generated IoT statistical snapshot at {now}: latency={stat_snapshot.avg_network_latency}ms, active_alerts={stat_snapshot.active_alerts_count}")
        return stat_snapshot
    except Exception as e:
        db.rollback()
        logger.error(f"Error computing IoT statistics: {e}", exc_info=True)
        return None
