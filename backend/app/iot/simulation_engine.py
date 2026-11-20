import time
import random
import logging
import threading
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.database import SessionLocal

# Core models
from app.models.models import (
    IoTDevice, SensorReading, IoTDeviceHealthLog, 
    EnvironmentLog, HardwareAlert, SimulationSession, 
    SimulationEventLog, SensorAnomaly
)
from app.iot.ingestion import IngestionGateway
import uuid

# HAL, Event Bus, Heartbeat, and Diagnostics
from app.iot.configuration import TEMP_MAX, TEMP_MIN, HUMID_MAX, HUMID_MIN, RACK_WEIGHT_MAX
from app.iot.hal import HAL
from app.iot.event_bus import EventBus
from app.iot.heartbeat_monitor import check_device_heartbeats
from app.iot.diagnostics import cap_database_tables

logger = logging.getLogger("iot_simulation_engine")

class SimulationEngine:
    """Manages the lifecycle and execution of the background IoT simulation loop."""
    
    _thread: threading.Thread = None
    _stop_event = threading.Event()
    _lock = threading.Lock()

    @classmethod
    def start(cls):
        """Starts the background simulation worker thread if not already running."""
        with cls._lock:
            db = SessionLocal()
            try:
                session = db.query(SimulationSession).first()
                if not session:
                    session = SimulationSession(status="Running", frequency_multiplier=1.0)
                    db.add(session)
                else:
                    session.status = "Running"
                db.commit()
            finally:
                db.close()

            if cls._thread and cls._thread.is_alive():
                logger.info("Simulation thread is already running.")
                return

            cls._stop_event.clear()
            cls._thread = threading.Thread(target=cls._run_loop, name="IoT-Simulation-Worker", daemon=True)
            cls._thread.start()
            logger.info("Background IoT simulation thread started.")

    @classmethod
    def stop(cls):
        """Stops the background simulation worker."""
        with cls._lock:
            db = SessionLocal()
            try:
                session = db.query(SimulationSession).first()
                if session:
                    session.status = "Stopped"
                    db.commit()
            finally:
                db.close()

            cls._stop_event.set()
            if cls._thread:
                cls._thread.join(timeout=2.0)
                cls._thread = None
            logger.info("Background IoT simulation thread stopped.")

    @classmethod
    def pause(cls):
        """Pauses the simulation (session status set to Paused)."""
        db = SessionLocal()
        try:
            session = db.query(SimulationSession).first()
            if session:
                session.status = "Paused"
                db.commit()
                logger.info("Simulation session paused.")
        finally:
            db.close()

    @classmethod
    def _run_loop(cls):
        """The main simulation loop running in a background thread."""
        logger.info("Entering simulation loop...")
        last_tick_time = time.time()
        
        while not cls._stop_event.is_set():
            db = SessionLocal()
            try:
                session = db.query(SimulationSession).first()
                if not session or session.status == "Stopped":
                    logger.info("Simulation session stopped. Exiting thread loop.")
                    break
                
                if session.status == "Paused":
                    time.sleep(1.0)
                    continue

                # Calculate tick interval based on multiplier
                # Base tick is 5 seconds
                multiplier = session.frequency_multiplier or 1.0
                sleep_interval = max(0.5, 5.0 / multiplier)

                now = time.time()
                elapsed = now - last_tick_time
                last_tick_time = now

                # Execute one simulation step
                cls._simulation_step(db, elapsed)

            except Exception as e:
                logger.error(f"Error in simulation loop step: {e}", exc_info=True)
            finally:
                db.close()

            # Sleep until next tick, checking stop event periodically
            slept = 0.0
            while slept < sleep_interval:
                if cls._stop_event.is_set():
                    break
                time.sleep(0.5)
                slept += 0.5

    @classmethod
    def _simulation_step(cls, db: Session, elapsed_seconds: float):
        """Runs simulations for all registered devices."""
        devices = db.query(IoTDevice).all()
        now_dt = datetime.utcnow()
        elapsed_hours = elapsed_seconds / 3600.0

        # Maintain zone-wide lists for averaging environmental logs
        zone_temps = {}
        zone_humids = {}

        for device in devices:
            # Random device crash/offline simulation (0.5% probability per step if online)
            if device.status == "Online" and random.random() < 0.005:
                device.status = "Offline"
                logger.warning(f"Device {device.device_id} experienced simulated hardware/connection crash!")
                db.commit()
                continue
            
            # Random offline device recovery (5% probability per step if offline)
            if device.status == "Offline" and random.random() < 0.05:
                device.status = "Online"
                device.last_heartbeat = now_dt
                device.last_communication = now_dt
                logger.info(f"Device {device.device_id} reconnected / recovered.")
                db.commit()
                # Resolve any active OFFLINE alerts for this device
                alerts = db.query(HardwareAlert).filter(
                    HardwareAlert.device_id == device.device_id,
                    HardwareAlert.alert_type == "OFFLINE",
                    HardwareAlert.resolved == False
                ).all()
                for a in alerts:
                    a.resolved = True
                    a.resolved_at = now_dt
                db.commit()

            if device.status != "Online":
                continue

            # Update battery and signal strength
            from app.iot.virtual_esp32 import VirtualESP32
            device.signal_strength = VirtualESP32.get_signal_strength(device.signal_strength)
            device.battery_level = VirtualESP32.get_battery_level(device.battery_level)
            device.uptime += elapsed_hours
            device.last_communication = now_dt

            # Handle low battery alerts
            if device.battery_level < 15.0:
                alert_exists = db.query(HardwareAlert).filter(
                    HardwareAlert.device_id == device.device_id,
                    HardwareAlert.alert_type == "BATTERY_LOW",
                    HardwareAlert.resolved == False
                ).first()
                if not alert_exists:
                    alert_desc = f"Device {device.device_id} battery level is critical: {device.battery_level}%"
                    alert = HardwareAlert(
                        device_id=device.device_id,
                        alert_type="BATTERY_LOW",
                        severity="Warning",
                        description=alert_desc,
                        resolved=False
                    )
                    db.add(alert)
                    EventBus.publish("ALERT", {
                        "device_id": device.device_id,
                        "alert_type": "BATTERY_LOW",
                        "severity": "Warning",
                        "description": alert_desc,
                        "timestamp": now_dt.isoformat()
                    })

            # Simulate device behaviors based on type
            if device.device_type == "DHT22":
                try:
                    temp, humid = HAL.read_dht22(device.device_id, device.warehouse_zone)
                    
                    gateway = IngestionGateway(db)
                    
                    # Ingest via gateway instead of DB add directly
                    gateway.ingest_sensor_event({
                        "event_id": str(uuid.uuid4()),
                        "device_id": device.device_id,
                        "sensor_type": "TEMPERATURE",
                        "value": temp,
                        "unit": "°C",
                        "warehouse_id": device.warehouse_id,
                        "zone_id": device.warehouse_zone,
                        "source": "SIMULATED",
                        "quality": "GOOD"
                    })
                    
                    gateway.ingest_sensor_event({
                        "event_id": str(uuid.uuid4()),
                        "device_id": device.device_id,
                        "sensor_type": "HUMIDITY",
                        "value": humid,
                        "unit": "%",
                        "warehouse_id": device.warehouse_id,
                        "zone_id": device.warehouse_zone,
                        "source": "SIMULATED",
                        "quality": "GOOD"
                    })

                    # Aggregate for environmental averages
                    zone = device.warehouse_zone or "General Zone"
                    if zone not in zone_temps:
                        zone_temps[zone] = []
                        zone_humids[zone] = []
                    zone_temps[zone].append(temp)
                    zone_humids[zone].append(humid)

                    # Check threshold breaches
                    cls._check_env_thresholds(db, device.device_id, temp, humid)
                except Exception as e:
                    device.error_count += 1
                    logger.error(f"Error reading virtual DHT22 {device.device_id}: {e}")

            elif device.device_type == "LOAD_CELL":
                try:
                    weight = HAL.read_hx711(db, device.device_id, device.rack_code)
                    
                    gateway = IngestionGateway(db)
                    gateway.ingest_sensor_event({
                        "event_id": str(uuid.uuid4()),
                        "device_id": device.device_id,
                        "sensor_type": "WEIGHT",
                        "value": weight,
                        "unit": "kg",
                        "warehouse_id": device.warehouse_id,
                        "zone_id": device.warehouse_zone,
                        "rack_id": device.rack_code,
                        "source": "SIMULATED",
                        "quality": "GOOD"
                    })

                    # Check weight thresholds
                    if weight > RACK_WEIGHT_MAX:
                        alert_exists = db.query(HardwareAlert).filter(
                            HardwareAlert.device_id == device.device_id,
                            HardwareAlert.alert_type == "THRESHOLD_BREACH",
                            HardwareAlert.resolved == False
                        ).first()
                        if not alert_exists:
                            alert_desc = f"Rack overload detected on {device.rack_code} by load cell {device.device_id}: {weight}kg exceeds max {RACK_WEIGHT_MAX}kg."
                            db.add(HardwareAlert(
                                device_id=device.device_id,
                                alert_type="THRESHOLD_BREACH",
                                severity="Warning",
                                description=alert_desc,
                                resolved=False
                            ))
                            EventBus.publish("ALERT", {
                                "device_id": device.device_id,
                                "alert_type": "THRESHOLD_BREACH",
                                "severity": "Warning",
                                "description": alert_desc,
                                "timestamp": now_dt.isoformat()
                            })
                except Exception as e:
                    device.error_count += 1
                    logger.error(f"Error reading virtual load cell {device.device_id}: {e}")

            elif device.device_type == "RFID_READER":
                # 15% probability of scan event per tick
                if random.random() < 0.15:
                    try:
                        scan_payload = HAL.scan_rfid(db, device.device_id, device.warehouse_zone)
                        if "error" not in scan_payload:
                            gateway = IngestionGateway(db)
                            
                            rfid_uid = scan_payload.get("rfid_uid", "")
                            action = scan_payload.get("event_type", "TAG_DETECTED")
                            
                            # Ingest via gateway for deduplication and intelligence analysis
                            gateway.ingest_rfid_event({
                                "event_id": str(uuid.uuid4()),
                                "device_id": device.device_id,
                                "rfid_uid": rfid_uid,
                                "action": action,
                                "product_id": scan_payload.get("product_id"),
                                "warehouse_id": device.warehouse_id,
                                "zone_id": device.warehouse_zone,
                                "rack_code": scan_payload.get("rack_code"),
                                "source": "SIMULATED",
                                "signal_strength": -55.0,
                                "confidence": 0.95
                            })
                            EventBus.publish("RFID_SCAN", scan_payload)
                    except Exception as e:
                        device.error_count += 1
                        logger.error(f"Error executing virtual RFID scan: {e}")

            elif device.device_type == "ESP32_CAM":
                # 10% probability of shelf audit scan event per tick
                if random.random() < 0.10:
                    try:
                        audit_payload = HAL.capture_camera(db, device.device_id, device.rack_code)
                        EventBus.publish("CAMERA_SCAN", audit_payload)

                        # Handle visual audit mismatch warnings
                        if audit_payload.get("audit_mismatch"):
                            alert_desc = audit_payload.get("audit_details")
                            # Check if alert already logged
                            alert_exists = db.query(HardwareAlert).filter(
                                HardwareAlert.device_id == device.device_id,
                                HardwareAlert.alert_type == "AUDIT_MISMATCH",
                                HardwareAlert.resolved == False
                            ).first()
                            if not alert_exists:
                                db.add(HardwareAlert(
                                    device_id=device.device_id,
                                    alert_type="AUDIT_MISMATCH",
                                    severity="Warning",
                                    description=alert_desc,
                                    resolved=False
                                ))
                                EventBus.publish("ALERT", {
                                    "device_id": device.device_id,
                                    "alert_type": "AUDIT_MISMATCH",
                                    "severity": "Warning",
                                    "description": alert_desc,
                                    "timestamp": now_dt.isoformat()
                                })
                    except Exception as e:
                        device.error_count += 1
                        logger.error(f"Error executing virtual camera scan: {e}")

            elif device.device_type in ("RASPI", "ESP32"):
                # Write basic health logs
                cpu_temp = round(35.0 + random.uniform(-2.0, 5.0), 2)
                packets = random.randint(10, 50)
                lost = random.randint(0, 1)
                latency = round(3.0 + random.uniform(0.5, 10.0), 1)
                
                db.add(IoTDeviceHealthLog(
                    device_id=device.device_id,
                    cpu_temperature=cpu_temp,
                    packet_count=packets,
                    packets_lost=lost,
                    latency=latency
                ))

        # 1. Store environment logs (zone averages)
        for zone, temps in zone_temps.items():
            avg_t = sum(temps) / len(temps)
            avg_h = sum(zone_humids[zone]) / len(zone_humids[zone])
            db.add(EnvironmentLog(zone_name=zone, average_temperature=avg_t, average_humidity=avg_h))

        # 2. Check for offline devices (Heartbeat monitor watchdog)
        check_device_heartbeats(db)

        # 3. Cap database tables to prevent SQLite bloating
        cap_database_tables(db)

        # Commit all step changes
        db.commit()

    @classmethod
    def _check_env_thresholds(cls, db: Session, device_id: str, temp: float, humid: float):
        """Helper to monitor temperature/humidity breaches and trigger hardware alerts."""
        now = datetime.utcnow()
        alert_desc = None
        alert_type = "THRESHOLD_BREACH"
        severity = "Warning"

        # Check temperature thresholds
        if temp > TEMP_MAX:
            alert_desc = f"Temperature high alert from {device_id}: {temp}°C exceeds max {TEMP_MAX}°C."
            severity = "Critical"
        elif temp < TEMP_MIN:
            alert_desc = f"Temperature low alert from {device_id}: {temp}°C is below min {TEMP_MIN}°C."
            severity = "Critical"

        # Check humidity thresholds
        if humid > HUMID_MAX:
            alert_desc = f"Humidity high alert from {device_id}: {humid}% exceeds max {HUMID_MAX}%."
        elif humid < HUMID_MIN:
            alert_desc = f"Humidity low alert from {device_id}: {humid}% is below min {HUMID_MIN}%."

        if alert_desc:
            # Check if this alert is already active (unresolved)
            alert_exists = db.query(HardwareAlert).filter(
                HardwareAlert.device_id == device_id,
                HardwareAlert.alert_type == alert_type,
                HardwareAlert.resolved == False
            ).first()

            if not alert_exists:
                db.add(HardwareAlert(
                    device_id=device_id,
                    alert_type=alert_type,
                    severity=severity,
                    description=alert_desc,
                    resolved=False
                ))
                EventBus.publish("ALERT", {
                    "device_id": device_id,
                    "alert_type": alert_type,
                    "severity": severity,
                    "description": alert_desc,
                    "timestamp": now.isoformat()
                })
        else:
            # If values returned to normal, resolve active alerts for this device
            active_alerts = db.query(HardwareAlert).filter(
                HardwareAlert.device_id == device_id,
                HardwareAlert.alert_type == alert_type,
                HardwareAlert.resolved == False
            ).all()
            for alert in active_alerts:
                alert.resolved = True
                alert.resolved_at = now
                logger.info(f"Automatically resolved threshold alert for {device_id}. Readings within limits.")
