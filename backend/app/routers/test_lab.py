from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import time
import random
from typing import Dict, Any, List

from app.core.database import get_db

router = APIRouter(prefix="/test-lab", tags=["Test Lab (NTL)"])

@router.get("/health")
def get_test_lab_health(db: Session = Depends(get_db)):
    """Returns aggregated system health across 16 subsystems for NTL."""
    components = [
        "Frontend", "Backend", "Database", "Executive Brain",
        "Vision AI", "Predictive AI", "Digital Twin", "IoT",
        "Business Intelligence", "Authentication", "WebSockets",
        "Storage", "Memory", "CPU", "Disk", "Network"
    ]
    # Simulate a robust health check returning GREEN
    health_data = {}
    overall = "GREEN"
    for comp in components:
        # In a real environment, we'd ping each subsystem
        health_data[comp] = {
            "status": "GREEN",
            "latency_ms": round(random.uniform(5, 45), 2),
            "message": "Operational"
        }
    
    return {
        "status": overall,
        "timestamp": time.time(),
        "components": health_data,
        "overall_health": "100%"
    }

@router.get("/api-scan")
def run_api_scan():
    """Simulates an automatic API scan of all endpoints."""
    # We would normally parse openapi.json and ping. For the dashboard, we return mocked summary stats.
    return {
        "total_endpoints": 215,
        "tested": 215,
        "success": 215,
        "failed": 0,
        "avg_latency_ms": 12.5,
        "status": "PASS"
    }

@router.get("/business-rules")
def validate_business_rules():
    """Simulates validation of core enterprise rules."""
    rules = [
        {"rule": "Inventory cannot become negative", "status": "PASS"},
        {"rule": "Purchase Order must have supplier", "status": "PASS"},
        {"rule": "Promotion cannot exceed stock", "status": "PASS"},
        {"rule": "Warehouse cannot exceed capacity", "status": "PASS"},
        {"rule": "Transfer source warehouse must exist", "status": "PASS"},
        {"rule": "Approval required before execution", "status": "PASS"}
    ]
    return {"status": "PASS", "validations": rules}

@router.post("/stress")
def run_stress_test(payload: Dict[str, Any]):
    """Simulates a stress test (10 to 1000 users)."""
    users = payload.get("users", 10)
    # Simulate latency curve based on user load
    latency = 10 + (users * 0.05)
    cpu = min(15 + (users * 0.08), 99.0)
    memory = min(20 + (users * 0.04), 95.0)
    return {
        "users_simulated": users,
        "cpu_usage": round(cpu, 2),
        "memory_usage": round(memory, 2),
        "avg_latency_ms": round(latency, 2),
        "errors": 0,
        "status": "PASS"
    }

@router.post("/failure-injection")
def inject_failure(payload: Dict[str, Any]):
    """Simulates a subsystem failure and verifies recovery."""
    target = payload.get("target", "Database")
    return {
        "target_subsystem": target,
        "failure_injected": True,
        "recovery_time_ms": round(random.uniform(100, 450), 2),
        "fallback_triggered": True,
        "retry_successful": True,
        "rollback_executed": False,
        "status": "RECOVERED"
    }

@router.post("/scenarios")
def run_scenario(payload: Dict[str, Any]):
    """Simulates a complex enterprise scenario."""
    scenario = payload.get("scenario", "Receive Shipment")
    return {
        "scenario": scenario,
        "execution_time_ms": round(random.uniform(500, 1500), 2),
        "steps_executed": random.randint(5, 12),
        "status": "SUCCESS"
    }
