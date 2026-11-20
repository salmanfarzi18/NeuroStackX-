from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from app.core.database import get_db
from app.routers.auth import get_current_user, check_role
from app.models.models import User
from .service import DigitalTwinService
from .schemas import (
    WarehouseRackSchema,
    WarehouseZoneSchema,
    DigitalTwinEventSchema,
    WarehouseHealthStatisticsSchema,
    RunSimulationResponse,
    OptimizationRecommendationSchema,
    PredictiveUtilizationResponse,
    DigitalTwinDashboardResponse
)

router = APIRouter(prefix="/api/digital-twin", tags=["Warehouse Digital Twin"])

write_access = check_role(["admin", "manager"])

@router.get("/dashboard", response_model=DigitalTwinDashboardResponse)
def get_dashboard_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves full digital twin dashboard payload."""
    try:
        service = DigitalTwinService(db)
        return service.get_dashboard_data()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

@router.post("/run")
def run_digital_twin_pipeline(
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """Runs digital twin evaluation, updates racks/zones state, and logs events."""
    service = DigitalTwinService(db)
    return service.run_pipeline()

@router.get("/health")
def get_health_score(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves current warehouse health score metrics."""
    service = DigitalTwinService(db)
    return service.health_engine.calculate_warehouse_health()

@router.get("/racks", response_model=List[WarehouseRackSchema])
def get_racks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves all layout racks status."""
    service = DigitalTwinService(db)
    service.initialize_racks_and_zones()
    from app.models.models import WarehouseRack
    racks = db.query(WarehouseRack).all()
    for r in racks:
        r.expiry_risks = service.get_expiry_risks_for_rack(r)
    return racks

@router.get("/zones", response_model=List[WarehouseZoneSchema])
def get_zones(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves functional zones status."""
    service = DigitalTwinService(db)
    service.initialize_racks_and_zones()
    from app.models.models import WarehouseZone
    return db.query(WarehouseZone).all()

@router.get("/events", response_model=List[DigitalTwinEventSchema])
def get_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves digital twin alerts and logs."""
    from app.models.models import DigitalTwinEvent
    return db.query(DigitalTwinEvent).order_by(DigitalTwinEvent.created_at.desc()).limit(100).all()

@router.get("/optimization", response_model=List[OptimizationRecommendationSchema])
def get_optimizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves suggested relocations and storage optimizations."""
    service = DigitalTwinService(db)
    return service.space_optimizer.generate_recommendations()

@router.get("/predictive", response_model=PredictiveUtilizationResponse)
def get_predictive_utilization(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves 7/15/30 days storage forecasts."""
    service = DigitalTwinService(db)
    return service.predictive_engine.predict_utilization()

@router.get("/statistics", response_model=List[WarehouseHealthStatisticsSchema])
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves historical warehouse health performance stats."""
    from app.models.models import WarehouseHealthStatistics
    return db.query(WarehouseHealthStatistics).order_by(WarehouseHealthStatistics.created_at.desc()).limit(100).all()

@router.post("/simulate", response_model=RunSimulationResponse)
def run_simulation(
    scenario: str = Query(..., description="Simulation scenario key"),
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """Executes what-if simulation scenarios on the twin engine."""
    service = DigitalTwinService(db)
    res = service.simulation_engine.run_simulation(scenario)
    return RunSimulationResponse(**res)
