import asyncio
import json
import logging
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Database dependencies & models
from app.core.database import get_db
from app.models.models import (
    IoTDevice, RFIDTag, RFIDEvent, SensorReading, 
    IoTDeviceHealthLog, EnvironmentLog, HardwareAlert, 
    SimulationSession, SimulationEventLog, IoTStatistic, EventReplayLog
)

# Registry, manager, HAL, engines
from app.iot.device_registry import register_device, get_device, get_devices, update_device, delete_device
from app.iot.device_manager import bootstrap_devices, assign_device_to_zone
from app.iot.hal import HAL
from app.iot.websocket_gateway import manager
from app.iot.simulation_engine import SimulationEngine
from app.iot.replay_engine import ReplayEngine
from app.iot.analytics_engine import compute_iot_statistics
from app.iot.diagnostics import resolve_hardware_alert
from app.routers.auth import verify_telemetry_session

logger = logging.getLogger("iot_router")

router = APIRouter(prefix="/iot", tags=["iot"])

# ==================== PYDANTIC SCHEMAS ====================

class DeviceRegisterSchema(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    mac_address: str
    ip_address: Optional[str] = "127.0.0.1"
    warehouse_zone: Optional[str] = None
    rack_code: Optional[str] = None
    mode: Optional[str] = "SIMULATION"
    status: Optional[str] = "Offline"

class DeviceUpdateSchema(BaseModel):
    device_name: Optional[str] = None
    warehouse_zone: Optional[str] = None
    rack_code: Optional[str] = None
    mode: Optional[str] = None
    status: Optional[str] = None
    firmware_version: Optional[str] = None
    ip_address: Optional[str] = None

class DeviceActionSchema(BaseModel):
    action_type: str  # e.g., "ping", "read_dht", "read_weight", "scan_rfid", "capture_cam", "write_gpio"
    pin: Optional[int] = None
    pin_value: Optional[int] = None  # 0 or 1
    event_type: Optional[str] = None # For RFID entry/exit

class SimulationSpeedSchema(BaseModel):
    multiplier: float

class ReplayStartSchema(BaseModel):
    session_id: int

# ==================== DEVICE MANAGEMENT ====================

@router.post("/bootstrap", status_code=201)
def trigger_bootstrap(db: Session = Depends(get_db)):
    """Triggers default device population if the registry is empty."""
    bootstrap_devices(db)
    return {"message": "IoT devices bootstrapped successfully if empty."}

@router.get("/devices")
def list_iot_devices(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lists all registered IoT devices."""
    # Run bootstrap just in case it hasn't been run yet
    bootstrap_devices(db)
    return get_devices(db, skip, limit)

@router.post("/devices", status_code=201)
def add_iot_device(device_in: DeviceRegisterSchema, db: Session = Depends(get_db)):
    """Registers a new IoT device."""
    dev = register_device(db, device_in.dict())
    return dev

@router.get("/devices/{device_id}")
def read_iot_device(device_id: str, db: Session = Depends(get_db)):
    """Retrieves a single IoT device's detail."""
    dev = get_device(db, device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")
    return dev

@router.put("/devices/{device_id}")
def edit_iot_device(device_id: str, device_update: DeviceUpdateSchema, db: Session = Depends(get_db)):
    """Updates an IoT device's properties."""
    dev = update_device(db, device_id, device_update.dict(exclude_unset=True))
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")
    return dev

@router.delete("/devices/{device_id}")
def remove_iot_device(device_id: str, db: Session = Depends(get_db)):
    """Deletes an IoT device."""
    success = delete_device(db, device_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")
    return {"message": f"Device {device_id} deleted successfully."}

@router.post("/devices/{device_id}/action")
def execute_device_action(device_id: str, action: DeviceActionSchema, db: Session = Depends(get_db)):
    """Sends a control command or diagnostic action to a device via the HAL."""
    dev = get_device(db, device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")

    if dev.status != "Online" and action.action_type != "ping":
        raise HTTPException(status_code=400, detail=f"Device {device_id} is offline. Cannot execute actions.")

    try:
        if action.action_type == "ping":
            success = HAL.ping(dev.device_id, dev.device_type)
            return {"device_id": device_id, "action": "ping", "success": success}

        elif action.action_type == "read_dht":
            if dev.device_type != "DHT22":
                raise HTTPException(status_code=400, detail="Device is not a DHT22 sensor.")
            temp, humid = HAL.read_dht22(dev.device_id, dev.warehouse_zone)
            return {"device_id": device_id, "temperature": temp, "humidity": humid}

        elif action.action_type == "read_weight":
            if dev.device_type != "LOAD_CELL":
                raise HTTPException(status_code=400, detail="Device is not a Load Cell.")
            weight = HAL.read_hx711(db, dev.device_id, dev.rack_code)
            return {"device_id": device_id, "weight": weight, "unit": "kg"}

        elif action.action_type == "scan_rfid":
            if dev.device_type != "RFID_READER":
                raise HTTPException(status_code=400, detail="Device is not an RFID Reader.")
            scan_payload = HAL.scan_rfid(db, dev.device_id, dev.warehouse_zone, action.event_type)
            return {"device_id": device_id, "scan_result": scan_payload}

        elif action.action_type == "capture_cam":
            if dev.device_type != "ESP32_CAM":
                raise HTTPException(status_code=400, detail="Device is not an ESP32 Camera.")
            capture_payload = HAL.capture_camera(db, dev.device_id, dev.rack_code)
            return {"device_id": device_id, "capture_result": capture_payload}

        elif action.action_type == "write_gpio":
            if action.pin is None or action.pin_value is None:
                raise HTTPException(status_code=400, detail="GPIO actions require 'pin' and 'pin_value'.")
            success = HAL.write_gpio(dev.device_id, action.pin, action.pin_value)
            return {"device_id": device_id, "pin": action.pin, "value": action.pin_value, "success": success}

        else:
            raise HTTPException(status_code=400, detail=f"Unsupported action type: {action.action_type}")

    except Exception as e:
        logger.error(f"Action {action.action_type} failed on {device_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Action execution error: {str(e)}")

# ==================== EXTERNAL INGESTION ====================

class IoTPayloadSchema(BaseModel):
    device_id: str
    reading_type: str  # e.g., "temperature", "humidity", "weight", "rfid"
    value: float | str
    timestamp: Optional[str] = None

@router.post("/ingest")
def ingest_iot_data(payload: IoTPayloadSchema, db: Session = Depends(get_db)):
    """Receives structured IoT payloads from physical hardware or external deterministic simulators."""
    dev = get_device(db, payload.device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {payload.device_id} not registered.")
    
    # Store reading
    ts = datetime.fromisoformat(payload.timestamp.replace("Z", "+00:00")) if payload.timestamp else datetime.utcnow()
    
    reading = SensorReading(
        device_id=dev.device_id,
        sensor_type=payload.reading_type,
        value=str(payload.value),
        unit="raw",
        created_at=ts
    )
    db.add(reading)
    db.commit()
    
    # Log via event bus to notify other systems
    from app.iot.event_bus import EventBus
    EventBus.publish("SENSOR_READING", {
        "device_id": dev.device_id,
        "type": payload.reading_type,
        "value": payload.value,
        "timestamp": ts.isoformat()
    })
    
    return {"message": "Data ingested successfully.", "device_id": payload.device_id}

@router.post("/scenario/trigger")
def trigger_e2e_scenario(db: Session = Depends(get_db)):
    """Triggers the End-to-End Phase 6 Scenario: High temp + RFID movement + AI Agent Triggers."""
    from app.iot.ingestion import IngestionGateway
    import uuid
    import time
    gateway = IngestionGateway(db)
    
    # 1. Trigger Temperature Anomaly
    r1 = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": "DHT22-GEN-01",
        "sensor_type": "TEMPERATURE",
        "value": 45.0,  # High temp
        "unit": "°C",
        "warehouse_id": 1,
        "zone_id": "General Zone",
        "source": "SIMULATED",
        "quality": "GOOD"
    })
    
    # 2. Trigger RFID Product Movement
    r2 = gateway.ingest_rfid_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "RFID_DETECTED",
        "device_id": "RFID-ENTRY-01",
        "rfid_uid": "E2E-TEST-TAG-001",
        "action": "TAG_DETECTED",
        "product_id": 1, # Make sure product 1 exists, usually does in seeds
        "warehouse_id": 1,
        "zone_id": "Dock Entry Zone",
        "rack_code": "A1",
        "source": "SIMULATED",
        "signal_strength": -40.0,
        "confidence": 0.99
    })
    
    return {
        "message": "Scenario triggered successfully! Check anomalies, inventory, and websockets.",
        "sensor_ingest": bool(r1),
        "rfid_ingest": bool(r2)
    }

# ==================== TELEMETRY & ALERTS ====================

@router.get("/telemetry")
def get_telemetry(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves the latest sensor telemetry readings."""
    return db.query(SensorReading).order_by(SensorReading.created_at.desc()).limit(limit).all()

@router.get("/alerts")
def get_alerts(resolved: Optional[bool] = None, limit: int = 50, db: Session = Depends(get_db)):
    """Retrieves list of active and/or resolved hardware alerts."""
    query = db.query(HardwareAlert)
    if resolved is not None:
        query = query.filter(HardwareAlert.resolved == resolved)
    return query.order_by(HardwareAlert.created_at.desc()).limit(limit).all()

@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    """Resolves an active hardware alert."""
    success = resolve_hardware_alert(db, alert_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
    return {"message": f"Alert {alert_id} resolved successfully."}

# ==================== SIMULATION SERVICES ====================

@router.get("/simulation/status")
def get_simulation_status(db: Session = Depends(get_db)):
    """Retrieves the current simulation session status."""
    session = db.query(SimulationSession).first()
    if not session:
        session = SimulationSession(status="Stopped", frequency_multiplier=1.0)
        db.add(session)
        db.commit()
        db.refresh(session)
    return {
        "status": session.status,
        "frequency_multiplier": session.frequency_multiplier,
        "is_recording": ReplayEngine._record_session_id is not None,
        "recording_session_id": ReplayEngine._record_session_id
    }

@router.post("/simulation/start")
def start_simulation(db: Session = Depends(get_db)):
    """Starts the background IoT simulation loop."""
    SimulationEngine.start()
    return {"message": "Simulation started successfully."}

@router.post("/simulation/stop")
def stop_simulation(db: Session = Depends(get_db)):
    """Stops the background IoT simulation loop."""
    SimulationEngine.stop()
    return {"message": "Simulation stopped."}

@router.post("/simulation/pause")
def pause_simulation(db: Session = Depends(get_db)):
    """Pauses the simulation."""
    SimulationEngine.pause()
    return {"message": "Simulation paused."}

@router.post("/simulation/speed")
def change_simulation_speed(speed: SimulationSpeedSchema, db: Session = Depends(get_db)):
    """Modifies the ticks frequency of the simulation loop."""
    session = db.query(SimulationSession).first()
    if not session:
        raise HTTPException(status_code=404, detail="No simulation session found.")
    
    session.frequency_multiplier = speed.multiplier
    db.commit()
    return {"frequency_multiplier": speed.multiplier}

# ==================== EVENT REPLAY ====================

@router.post("/replay/start")
def start_replay_recording(record: ReplayStartSchema):
    """Starts recording event timeline for playback."""
    ReplayEngine.start_recording(record.session_id)
    return {"message": f"Recording started for session {record.session_id}."}

@router.post("/replay/stop")
def stop_replay_recording():
    """Stops the event recording."""
    ReplayEngine.stop_recording()
    return {"message": "Recording stopped."}

@router.post("/replay/play/{session_id}")
def trigger_replay_play(session_id: int):
    """Plays back the recorded events chronologically."""
    success = ReplayEngine.play_session(session_id)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to play session (already playing or empty).")
    return {"message": f"Playing back session {session_id} in background."}

@router.post("/replay/play/stop")
def trigger_replay_stop():
    """Stops active playback."""
    ReplayEngine.stop_playback()
    return {"message": "Playback stopped."}

# ==================== ANALYTICS Snapshot ====================

@router.get("/statistics")
def generate_snapshot_stats(db: Session = Depends(get_db)):
    """Computes, saves, and returns a fresh snapshot of IoT stats."""
    snapshot = compute_iot_statistics(db)
    if not snapshot:
        raise HTTPException(status_code=500, detail="Failed to calculate IoT statistics.")
    return snapshot

# ==================== WEBSOCKET ENDPOINT ====================

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Real-time WebSocket event gateway for the frontend Dashboard."""
    session_id, user_id, protocol = websocket.state.socket_auth
    await manager.connect(websocket, protocol)
    clock = asyncio.get_running_loop()
    verify_at = clock.time() + 30
    try:
        while True:
            now = clock.time()
            if now >= verify_at:
                await asyncio.to_thread(verify_telemetry_session, user_id, session_id)
                verify_at = now + 30
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=max(.01, verify_at - now))
            except TimeoutError:
                continue
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    except HTTPException:
        await websocket.close(code=1008)
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
    finally:
        manager.disconnect(websocket)
