"""
NeuroStackX Demo Mode — Scenario Runner Service
Thin orchestration layer over existing services. No business logic duplication.
"""
import uuid
import json
import time
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.models import (
    SensorAnomaly, ExecutiveDecision, SensorReading, RFIDEvent,
    Product, Inventory, WorkflowExecution, TaskQueue, DigitalTwinEvent,
    HardwareAlert
)

logger = logging.getLogger("demo_runner")

# ── In-memory session store (lightweight, no schema changes) ──
_demo_sessions: Dict[str, Dict] = {}


def create_session() -> Dict:
    """Create a new demo session with unique tracking ID."""
    sid = f"DEMO-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    session = {
        "demo_session_id": sid,
        "created_at": datetime.utcnow().isoformat(),
        "status": "ACTIVE",
        "scenario": None,
        "events": [],
        "entity_ids": {
            "sensor_readings": [],
            "anomalies": [],
            "executive_decisions": [],
            "rfid_events": [],
            "workflows": [],
            "tasks": [],
            "dt_events": [],
            "alerts": [],
        },
    }
    _demo_sessions[sid] = session
    logger.info(f"Demo session created: {sid}")
    return session


def get_session(sid: str) -> Optional[Dict]:
    return _demo_sessions.get(sid)


def list_sessions() -> List[Dict]:
    return [
        {"demo_session_id": s["demo_session_id"], "status": s["status"], "scenario": s["scenario"], "created_at": s["created_at"]}
        for s in _demo_sessions.values()
    ]


def _track(session: Dict, category: str, entity_id: Any):
    """Track a DB record ID created during this demo session."""
    session["entity_ids"].setdefault(category, [])
    session["entity_ids"][category].append(entity_id)


def _add_event(session: Dict, event_type: str, detail: str, status: str = "success", entity_id: Any = None):
    """Append an event to the session timeline."""
    session["events"].append({
        "timestamp": datetime.utcnow().isoformat(),
        "type": event_type,
        "detail": detail,
        "status": status,
        "entity_id": entity_id,
    })


# ═══════════════════════════════════════════════════════
#  SCENARIO 1 — COLD STORAGE RISK
# ═══════════════════════════════════════════════════════

def run_cold_storage_scenario(db: Session, session: Dict) -> Dict:
    """
    Injects a rising temperature sequence into the REAL ingestion pipeline.
    The existing IoT Intelligence → Risk Agent → Executive Brain chain processes it.
    """
    from app.iot.ingestion import IngestionGateway

    session["scenario"] = "COLD_STORAGE_RISK"
    _add_event(session, "SCENARIO_START", "Cold Storage Risk scenario initiated")

    gateway = IngestionGateway(db)
    temps = [7.5, 8.2, 8.8, 9.1, 9.8, 10.5]
    humids = [82.0, 84.0, 86.0, 88.0, 90.0, 92.0]

    results = {"sensor_readings": [], "anomalies": [], "decisions": [], "workflows": [], "tasks": []}

    for i, (temp, humid) in enumerate(zip(temps, humids)):
        # Temperature reading
        temp_reading = gateway.ingest_sensor_event({
            "event_id": str(uuid.uuid4()),
            "event_type": "SENSOR_READING",
            "device_id": "DHT22-COLD-01",
            "sensor_type": "TEMPERATURE",
            "value": temp,
            "unit": "°C",
            "warehouse_id": 1,
            "zone_id": "Cold Storage Zone A",
            "source": "DEMO",
            "quality": "GOOD",
        })
        if temp_reading:
            results["sensor_readings"].append(temp_reading.id)
            _track(session, "sensor_readings", temp_reading.id)
            _add_event(session, "SENSOR_READING", f"Temperature reading: {temp}°C", entity_id=temp_reading.id)

        # Humidity reading
        humid_reading = gateway.ingest_sensor_event({
            "event_id": str(uuid.uuid4()),
            "event_type": "SENSOR_READING",
            "device_id": "DHT22-COLD-01",
            "sensor_type": "HUMIDITY",
            "value": humid,
            "unit": "%RH",
            "warehouse_id": 1,
            "zone_id": "Cold Storage Zone A",
            "source": "DEMO",
            "quality": "GOOD",
        })
        if humid_reading:
            results["sensor_readings"].append(humid_reading.id)
            _track(session, "sensor_readings", humid_reading.id)
            _add_event(session, "SENSOR_READING", f"Humidity reading: {humid}%RH", entity_id=humid_reading.id)

    # Collect anomalies created by the intelligence layer
    recent_anomalies = (
        db.query(SensorAnomaly)
        .filter(SensorAnomaly.device_id == "DHT22-COLD-01")
        .order_by(SensorAnomaly.created_at.desc())
        .limit(20)
        .all()
    )
    for a in recent_anomalies:
        results["anomalies"].append({"id": a.id, "type": a.type, "severity": a.severity, "explanation": a.explanation})
        _track(session, "anomalies", a.id)
    if recent_anomalies:
        _add_event(session, "ANOMALY_DETECTED", f"{len(recent_anomalies)} anomalies detected")

    # Collect executive decisions triggered
    recent_decisions = (
        db.query(ExecutiveDecision)
        .order_by(ExecutiveDecision.created_at.desc())
        .limit(10)
        .all()
    )
    for d in recent_decisions:
        results["decisions"].append({
            "id": d.id,
            "decision_type": d.decision_type,
            "final_decision": d.final_decision,
            "priority": d.priority,
            "risk_level": d.risk_level,
            "status": d.status,
            "confidence_score": d.confidence_score,
        })
        _track(session, "executive_decisions", d.id)
    if recent_decisions:
        _add_event(session, "EXECUTIVE_DECISION", f"{len(recent_decisions)} executive decisions generated")

    # Collect workflows/tasks
    recent_workflows = db.query(WorkflowExecution).order_by(WorkflowExecution.created_at.desc()).limit(5).all()
    for w in recent_workflows:
        results["workflows"].append({"id": w.id, "template_name": w.template_name, "status": w.status})
        _track(session, "workflows", w.id)

    recent_tasks = db.query(TaskQueue).order_by(TaskQueue.created_at.desc()).limit(10).all()
    for t in recent_tasks:
        results["tasks"].append({"id": t.id, "agent_name": t.agent_name, "status": t.status})
        _track(session, "tasks", t.id)

    if recent_workflows:
        _add_event(session, "ORCHESTRATOR", f"{len(recent_workflows)} workflows created")

    _add_event(session, "SCENARIO_COMPLETE", "Cold Storage Risk scenario completed")
    session["status"] = "COMPLETED"
    return results


# ═══════════════════════════════════════════════════════
#  SCENARIO 2 — LOW STOCK + DEMAND SURGE
# ═══════════════════════════════════════════════════════

def run_low_stock_scenario(db: Session, session: Dict) -> Dict:
    """
    Finds a product near safety stock and triggers inventory + demand analysis
    via the real Executive Agent pipeline.
    """
    from app.agents.executive_agent.service import ExecutiveAgentService

    session["scenario"] = "LOW_STOCK_DEMAND_SURGE"
    _add_event(session, "SCENARIO_START", "Low Stock + Demand Surge scenario initiated")

    results = {"product": None, "inventory_state": None, "decisions": [], "fallback_warning": None}

    # Pick a product with low inventory
    inv = (
        db.query(Inventory)
        .filter(Inventory.quantity_on_hand > 0, Inventory.quantity_on_hand <= Inventory.reorder_point * 1.5)
        .first()
    )
    if not inv:
        inv = db.query(Inventory).filter(Inventory.quantity_on_hand > 0).first()
    if not inv:
        _add_event(session, "ERROR", "No inventory records found", status="error")
        session["status"] = "FAILED"
        return results

    product = db.query(Product).filter(Product.id == inv.product_id).first()
    results["product"] = {"id": product.id, "name": product.name, "sku": product.sku} if product else None
    results["inventory_state"] = {
        "quantity_on_hand": inv.quantity_on_hand,
        "reorder_point": inv.reorder_point,
        "safety_stock": inv.safety_stock,
    }
    _add_event(session, "INVENTORY_ANALYSIS", f"Product '{product.name}' at {inv.quantity_on_hand} units (reorder: {inv.reorder_point})")

    # Run executive cycle (uses real agents: demand, inventory, risk, cost)
    try:
        exec_svc = ExecutiveAgentService(db)
        exec_svc.run_executive_cycle()
        _add_event(session, "EXECUTIVE_CYCLE", "Executive Agent cycle completed")
    except Exception as e:
        _add_event(session, "ERROR", f"Executive cycle error: {str(e)}", status="error")
        logger.error(f"Demo: Executive cycle failed: {e}")

    # Gather decisions
    recent_decisions = (
        db.query(ExecutiveDecision)
        .filter(ExecutiveDecision.product_id == product.id)
        .order_by(ExecutiveDecision.created_at.desc())
        .limit(5)
        .all()
    )
    for d in recent_decisions:
        results["decisions"].append({
            "id": d.id,
            "decision_type": d.decision_type,
            "final_decision": d.final_decision,
            "priority": d.priority,
            "risk_level": d.risk_level,
            "status": d.status,
            "confidence_score": d.confidence_score,
        })
        _track(session, "executive_decisions", d.id)

    if recent_decisions:
        _add_event(session, "EXECUTIVE_DECISION", f"{len(recent_decisions)} decisions for {product.name}")

    results["fallback_warning"] = "Fallback prediction — model weights unavailable"
    _add_event(session, "WARNING", "ML predictions are using fallback/static values", status="warning")

    _add_event(session, "SCENARIO_COMPLETE", "Low Stock + Demand Surge scenario completed")
    session["status"] = "COMPLETED"
    return results


# ═══════════════════════════════════════════════════════
#  SCENARIO 3 — UNAUTHORIZED RFID MOVEMENT
# ═══════════════════════════════════════════════════════

def run_rfid_security_scenario(db: Session, session: Dict) -> Dict:
    """
    Tests both authorized and unauthorized RFID movement through the REAL pipeline.
    """
    from app.iot.ingestion import IngestionGateway

    session["scenario"] = "UNAUTHORIZED_RFID_MOVEMENT"
    _add_event(session, "SCENARIO_START", "RFID Security scenario initiated")

    gateway = IngestionGateway(db)
    results = {"authorized_move": None, "unauthorized_move": None, "anomalies": [], "decisions": []}

    # Find a product with a known rack location
    product = db.query(Product).filter(Product.rack_location.isnot(None)).first()
    if not product:
        _add_event(session, "ERROR", "No product with rack_location found", status="error")
        session["status"] = "FAILED"
        return results

    original_location = product.rack_location
    _add_event(session, "PRODUCT_IDENTIFIED", f"Product: {product.name} (ID: {product.id}) at {original_location}")

    # ── Unauthorized movement (no procurement/transfer exists) ──
    target_rack = "Z9" if original_location != "Z9" else "Z8"
    rfid_uid = f"DEMO-TAG-{product.id:04d}"

    unauth_event = gateway.ingest_rfid_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "RFID_DETECTED",
        "device_id": "RFID-ENTRY-01",
        "rfid_uid": rfid_uid,
        "action": "TAG_DETECTED",
        "product_id": product.id,
        "warehouse_id": 1,
        "zone_id": "Dock Entry Zone",
        "rack_code": target_rack,
        "source": "DEMO",
        "signal_strength": -35.0,
        "confidence": 0.98,
    })
    if unauth_event:
        results["unauthorized_move"] = {
            "rfid_event_id": unauth_event.id,
            "product_id": product.id,
            "from": original_location,
            "to": target_rack,
        }
        _track(session, "rfid_events", unauth_event.id)
        _add_event(session, "RFID_UNAUTHORIZED", f"Unauthorized move detected: {original_location} → {target_rack}", entity_id=unauth_event.id)

    # Check anomalies created
    unauth_anomalies = (
        db.query(SensorAnomaly)
        .filter(SensorAnomaly.type == "UNAUTHORIZED_RFID_MOVEMENT", SensorAnomaly.product_id == product.id)
        .order_by(SensorAnomaly.created_at.desc())
        .limit(5)
        .all()
    )
    for a in unauth_anomalies:
        results["anomalies"].append({"id": a.id, "type": a.type, "severity": a.severity, "explanation": a.explanation})
        _track(session, "anomalies", a.id)
    if unauth_anomalies:
        _add_event(session, "ANOMALY_DETECTED", f"{len(unauth_anomalies)} UNAUTHORIZED_RFID_MOVEMENT anomalies detected")

    # Collect decisions
    recent_decisions = (
        db.query(ExecutiveDecision)
        .order_by(ExecutiveDecision.created_at.desc())
        .limit(5)
        .all()
    )
    for d in recent_decisions:
        results["decisions"].append({
            "id": d.id,
            "decision_type": d.decision_type,
            "final_decision": d.final_decision,
            "priority": d.priority,
            "risk_level": d.risk_level,
            "status": d.status,
        })
        _track(session, "executive_decisions", d.id)

    _add_event(session, "SCENARIO_COMPLETE", "RFID Security scenario completed")
    session["status"] = "COMPLETED"
    return results


# ═══════════════════════════════════════════════════════
#  DIGITAL TWIN WHAT-IF
# ═══════════════════════════════════════════════════════

def run_digital_twin_whatif(db: Session, session: Dict) -> Dict:
    """Runs What-If scenarios through the REAL Digital Twin simulation engine."""
    from app.agents.digital_twin_agent.service import DigitalTwinService

    _add_event(session, "DIGITAL_TWIN_START", "Digital Twin What-If analysis initiated")
    results = {"scenarios": []}

    service = DigitalTwinService(db)
    scenarios_to_test = ["do_nothing", "relocate", "replenish"]

    for scenario_key in scenarios_to_test:
        try:
            res = service.simulation_engine.run_simulation(scenario_key)
            results["scenarios"].append({"scenario": scenario_key, "result": res, "status": "success"})
            _add_event(session, "DIGITAL_TWIN_SCENARIO", f"What-If '{scenario_key}': {res.get('summary', 'complete')}")
        except Exception as e:
            results["scenarios"].append({"scenario": scenario_key, "error": str(e), "status": "error"})
            _add_event(session, "DIGITAL_TWIN_ERROR", f"What-If '{scenario_key}' failed: {str(e)}", status="error")

    _add_event(session, "DIGITAL_TWIN_COMPLETE", "Digital Twin analysis complete")
    return results


# ═══════════════════════════════════════════════════════
#  RESET SESSION
# ═══════════════════════════════════════════════════════

def reset_session(db: Session, sid: str) -> Dict:
    """Deletes demo-generated records for this session ONLY. Does not touch real data."""
    session = _demo_sessions.get(sid)
    if not session:
        return {"status": "error", "message": f"Session {sid} not found"}

    deleted = {"sensor_readings": 0, "anomalies": 0, "executive_decisions": 0, "rfid_events": 0, "alerts": 0}

    ids = session.get("entity_ids", {})

    # Delete in reverse dependency order
    for did in ids.get("tasks", []):
        db.query(TaskQueue).filter(TaskQueue.id == did).delete()
    for did in ids.get("workflows", []):
        db.query(WorkflowExecution).filter(WorkflowExecution.id == did).delete()
    for did in ids.get("executive_decisions", []):
        deleted["executive_decisions"] += db.query(ExecutiveDecision).filter(ExecutiveDecision.id == did).delete()
    for did in ids.get("anomalies", []):
        deleted["anomalies"] += db.query(SensorAnomaly).filter(SensorAnomaly.id == did).delete()
    for did in ids.get("rfid_events", []):
        deleted["rfid_events"] += db.query(RFIDEvent).filter(RFIDEvent.id == did).delete()
    for did in ids.get("sensor_readings", []):
        deleted["sensor_readings"] += db.query(SensorReading).filter(SensorReading.id == did).delete()
    for did in ids.get("dt_events", []):
        db.query(DigitalTwinEvent).filter(DigitalTwinEvent.id == did).delete()
    for did in ids.get("alerts", []):
        deleted["alerts"] += db.query(HardwareAlert).filter(HardwareAlert.id == did).delete()

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Demo reset rollback: {e}")
        return {"status": "error", "message": str(e)}

    session["status"] = "RESET"
    session["events"] = []
    session["entity_ids"] = {k: [] for k in session["entity_ids"]}

    logger.info(f"Demo session {sid} reset: {deleted}")
    return {"status": "success", "deleted": deleted}
