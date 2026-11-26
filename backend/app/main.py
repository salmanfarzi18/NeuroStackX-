from fastapi import APIRouter, FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings
from app.core.database import engine, Base
from app.models import models
from app.routers import (
    auth, users, products, suppliers, inventory, sales, expenses, dashboard, forecast,
    inventory_agent, cost_agent, risk_agent, slow_moving_agent,
    orchestrator, executive_agent, procurement_agent, ai_assistant, registration,
    demo, public
)
from app.agents.expiry_agent import router as expiry_agent_router
from app.agents.promotion_agent import router as promotion_agent_router
from app.routers import fast_moving_agent as fast_moving_agent_router
from app.vision import router as vision_router
from app.agents.orchestrator_agent import router as orchestrator_agent_router
from app.agents.orchestrator_agent.scheduler import setup_orchestrator_scheduler
from app.agents.digital_twin_agent import router as digital_twin_agent_router
from app.iot.router import router as iot_router
from app.agents.predictive_intelligence.router import router as predictive_intelligence_router
from app.core.shared_memory.memory_router import router as shared_memory_router
from app.core.enterprise.router import router as enterprise_router
from app.core.network.router import router as network_router
from app.agents.business_intelligence.router import router as business_intelligence_router
from app.executive_brain.router import router as executive_brain_router
from app.executive_brain.planning_router import planning_router as executive_brain_planning_router
from app.executive_brain.execution_router import execution_router as executive_brain_execution_router
from app.executive_brain.reflection_router import router as executive_brain_reflection_router
from app.executive_brain.learning_router import router as executive_brain_learning_router
from app.executive_brain.collaboration_router import router as executive_brain_collaboration_router
from app.executive_brain.governance_router import router as executive_brain_governance_router
from app.executive_brain.autonomous_router import router as executive_brain_autonomous_router
from app.executive_brain.certification_router import router as executive_brain_certification_router
from app.routers.test_lab import router as test_lab_router
from app.models import eb_models  # Register EB v2.0 tables
import asyncio
from contextlib import suppress
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.core.database import SessionLocal
from app.agents.demand_agent.service import DemandAgentService
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.executive_agent.service import ExecutiveAgentService
from app.agents.fast_moving_agent.service import FastMovingAgentService
from app.agents.procurement_agent.service import ProcurementAgentService

if not settings.is_production:
    Base.metadata.create_all(bind=engine)


from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.core.responses import error_response
import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="NeuroStackX: Next-Gen Multi-Agent Warehouse Intelligence",
    version="1.0.0",
    openapi_url=None if settings.is_production else f"{settings.API_V1_STR}/openapi.json",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
)

# Set CORS origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def prevent_api_caching(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(f"{settings.API_V1_STR}/"):
        response.headers["Cache-Control"] = "private, no-store"
    return response

# Include Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(public.router, prefix=settings.API_V1_STR)
workspace = APIRouter(dependencies=[Depends(auth.authorize_workspace)])
workspace.include_router(users.router, prefix=settings.API_V1_STR)
workspace.include_router(products.router, prefix=settings.API_V1_STR)
workspace.include_router(suppliers.router, prefix=settings.API_V1_STR)
workspace.include_router(inventory.router, prefix=settings.API_V1_STR)
workspace.include_router(sales.router, prefix=settings.API_V1_STR)
workspace.include_router(expenses.router, prefix=settings.API_V1_STR)
workspace.include_router(dashboard.router, prefix=settings.API_V1_STR)
workspace.include_router(forecast.router, prefix=settings.API_V1_STR)
workspace.include_router(registration.router, prefix=settings.API_V1_STR)
workspace.include_router(iot_router, prefix=settings.API_V1_STR)
if settings.ENABLE_DEMO_TOOLS:
    workspace.include_router(demo.router, prefix=settings.API_V1_STR, dependencies=[Depends(auth.check_role(["admin"]))])

# Month 4 Agent Routers
workspace.include_router(inventory_agent.router)
workspace.include_router(cost_agent.router)
workspace.include_router(orchestrator.router)
workspace.include_router(risk_agent.router)
workspace.include_router(slow_moving_agent.router)
workspace.include_router(expiry_agent_router.router)
workspace.include_router(fast_moving_agent_router.router)
workspace.include_router(vision_router.router)
workspace.include_router(executive_agent.router, prefix="/api/agents/executive", tags=["Executive Agent"])
workspace.include_router(procurement_agent.router, prefix="/api/agents/procurement", tags=["Procurement Agent"])
workspace.include_router(ai_assistant.router, prefix=settings.API_V1_STR)
workspace.include_router(promotion_agent_router.router)
workspace.include_router(orchestrator_agent_router.router)
workspace.include_router(digital_twin_agent_router.router)
workspace.include_router(predictive_intelligence_router)
workspace.include_router(shared_memory_router)
workspace.include_router(enterprise_router)
workspace.include_router(network_router)
workspace.include_router(business_intelligence_router)

# NeuroStackX v2.0 – Executive Brain (Sprint 1)
workspace.include_router(executive_brain_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 2 - Planning)
workspace.include_router(executive_brain_planning_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 3 - Execution)
workspace.include_router(executive_brain_execution_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 4 - Reflection)
workspace.include_router(executive_brain_reflection_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 5 - Learning)
workspace.include_router(executive_brain_learning_router, prefix=settings.API_V1_STR)

# NeuroStackX v2.0 - Executive Brain (Sprint 6 - MACF)
workspace.include_router(executive_brain_collaboration_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 7 - Governance)
workspace.include_router(executive_brain_governance_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 8 - CAEO)
workspace.include_router(executive_brain_autonomous_router)

# NeuroStackX v2.0 - Executive Brain Certification
workspace.include_router(executive_brain_certification_router)

if settings.ENABLE_WAREHOUSE_OS:
    from app.warehouse_os.router import router as warehouse_os_router, run_simulator, telemetry

    workspace.include_router(warehouse_os_router, prefix=settings.API_V1_STR)
    app.add_api_websocket_route("/ws/telemetry", telemetry)
    app.add_api_websocket_route(f"{settings.API_V1_STR}/ws/telemetry", telemetry)

    @app.on_event("startup")
    async def start_warehouse_os():
        if settings.WAREHOUSE_OS_SEED_CATALOG and not settings.is_production:
            from app.seed import seed_db

            def seed_if_empty():
                with SessionLocal() as db:
                    empty = db.query(models.User).first() is None and db.query(models.Product).first() is None
                if empty:
                    seed_db()

            await asyncio.to_thread(seed_if_empty)
        app.state.warehouse_simulator = asyncio.create_task(run_simulator())

    @app.on_event("shutdown")
    async def stop_warehouse_os():
        runner = getattr(app.state, "warehouse_simulator", None)
        if runner:
            runner.cancel()
            with suppress(asyncio.CancelledError):
                await runner

# NeuroStackX Test Lab (NTL)
if settings.ENABLE_DEMO_TOOLS:
    workspace.include_router(test_lab_router, prefix=settings.API_V1_STR, dependencies=[Depends(auth.check_role(["admin"]))])

app.include_router(workspace)

async def daily_forecast_scheduler():
    # Wait 10 seconds to allow uvicorn server to bind ports completely
    await asyncio.sleep(10)
    while True:
        try:
            print("[Scheduler] Triggering daily automated forecasting task...")
            db = SessionLocal()
            service = DemandAgentService(db)
            
            # Since run_pipeline is synchronous (or CPU-bound), run it in a thread 
            # to prevent blocking the Uvicorn event loop and causing 'Failed to fetch'.
            # We use a wrapper since run_pipeline is defined as async but does sync work.
            def _run():
                import asyncio
                loop = asyncio.new_event_loop()
                loop.run_until_complete(service.run_pipeline())
                loop.close()
                
            await asyncio.to_thread(_run)
            db.close()
            print("[Scheduler] Automated daily forecasting run completed.")
        except Exception as e:
            print(f"[Scheduler] Daily forecast task failed: {e}")
        # Run every 24 hours
        await asyncio.sleep(86400)

def run_daily_expiry_agent():
    print("[APScheduler] Triggering daily expiry assessment...")
    db = SessionLocal()
    try:
        service = ExpiryAgentService(db)
        result = service.run_assessment()
        print(f"[APScheduler] Expiry assessment complete: {result}")
    except Exception as e:
        print(f"[APScheduler] Expiry assessment failed: {e}")
    finally:
        db.close()

def run_daily_promotion_agent():
    print("[APScheduler] Triggering daily promotion generation...")
    db = SessionLocal()
    try:
        service = PromotionAgentService(db)
        service.generate_promotions()
        print("[APScheduler] Promotion generation complete.")
    except Exception as e:
        print(f"[APScheduler] Promotion generation failed: {e}")
    finally:
        db.close()

def run_daily_executive_agent():
    print("[APScheduler] Triggering daily executive assessment...")
    db = SessionLocal()
    try:
        service = ExecutiveAgentService(db)
        # Placeholder for Executive Agent run logic, if it exists.
        # Assuming it has a generate_reports or run() method
        service.run_executive_cycle()
        print("[APScheduler] Executive assessment complete.")
    except Exception as e:
        print(f"[APScheduler] Executive assessment failed: {e}")
    finally:
        db.close()

def run_daily_demand_agent():
    print("[APScheduler] Triggering daily demand intelligence...")
    db = SessionLocal()
    try:
        from app.agents.demand_agent.service import DemandAgentService
        import asyncio
        service = DemandAgentService(db)
        # Using event loop to run async method in sync wrapper
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(service.run_pipeline())
        loop.close()
        print("[APScheduler] Demand intelligence complete.")
    except Exception as e:
        print(f"[APScheduler] Demand intelligence failed: {e}")
    finally:
        db.close()

def run_daily_fast_moving_agent():
    print("[APScheduler] Triggering daily fast moving product analysis...")
    db = SessionLocal()
    try:
        service = FastMovingAgentService(db)
        service.run_analysis()
        print("[APScheduler] Fast moving product analysis complete.")
    except Exception as e:
        print(f"[APScheduler] Fast moving product analysis failed: {e}")
    finally:
        db.close()

def run_daily_procurement_agent():
    print("[APScheduler] Triggering daily procurement agent...")
    db = SessionLocal()
    try:
        service = ProcurementAgentService(db)
        service.evaluate_inventory()
        print("[APScheduler] Procurement evaluation complete.")
    except Exception as e:
        print(f"[APScheduler] Procurement evaluation failed: {e}")
    finally:
        db.close()

def run_periodic_digital_twin_agent():
    print("[APScheduler] Triggering 30-minute Digital Twin assessment...")
    db = SessionLocal()
    try:
        from app.agents.digital_twin_agent.service import DigitalTwinService
        service = DigitalTwinService(db)
        result = service.run_pipeline()
        print(f"[APScheduler] Digital Twin pipeline completed: {result}")
    except Exception as e:
        print(f"[APScheduler] Digital Twin pipeline failed: {e}")
    finally:
        db.close()

@app.on_event("startup")
async def startup_event():
    if not settings.ENABLE_BACKGROUND_JOBS:
        return

    asyncio.create_task(daily_forecast_scheduler())
    
    # Run once at startup to seed database and initialize Digital Twin state
    try:
        run_periodic_digital_twin_agent()
    except Exception as e:
        print(f"Digital Twin startup seeding failed: {e}")

    # Seed predictive intelligence forecasts and run initial sweep
    try:
        db = SessionLocal()
        from app.agents.predictive_intelligence.service import PredictiveIntelligenceService
        res = PredictiveIntelligenceService.run_full_predictive_sweep(db)
        db.close()
        print(f"[Predictive Intelligence Startup] Seeding complete: {res}")
    except Exception as e:
        print(f"[Predictive Intelligence Startup] Seeding failed: {e}")

    # Bootstrap IoT devices and start simulation engine
    if settings.ENABLE_DEMO_TOOLS:
        try:
            from app.iot.device_manager import bootstrap_devices
            from app.iot.simulation_engine import SimulationEngine
            with SessionLocal() as db:
                bootstrap_devices(db)
            SimulationEngine.start()
            print("[IoT Startup] Development simulator started.")
        except Exception as e:
            print(f"[IoT Startup] Development simulator could not start: {e}")

    # Initialize APScheduler
    scheduler = AsyncIOScheduler()
    # Expiry & Promotion
    scheduler.add_job(run_daily_expiry_agent, 'cron', hour=8, minute=0)
    scheduler.add_job(run_daily_promotion_agent, 'cron', hour=8, minute=5)
    scheduler.add_job(run_daily_executive_agent, 'cron', hour=8, minute=10)
    
    # Fast Moving & Procurement Phase 11
    scheduler.add_job(run_daily_demand_agent, 'cron', hour=10, minute=0)
    scheduler.add_job(run_daily_fast_moving_agent, 'cron', hour=10, minute=5)
    scheduler.add_job(run_daily_executive_agent, 'cron', hour=10, minute=10) # Review fast moving
    scheduler.add_job(run_daily_procurement_agent, 'cron', hour=10, minute=15)
    
    # Digital Twin Assessment run every 30 minutes
    scheduler.add_job(run_periodic_digital_twin_agent, 'interval', minutes=30)
    
    # Setup Phase 13 Orchestrator Daily execution block (08:00 - 08:35)
    setup_orchestrator_scheduler(scheduler)
    
    scheduler.start()
    print("[Scheduler] APScheduler started. Phase 10: 08:00 AM block. Phase 11: 10:00 AM block. Phase 13: 08:00-08:35 block active.")

@app.get("/")
def root():
    return {"status": "online", "service": settings.PROJECT_NAME}


@app.get(f"{settings.API_V1_STR}/health")
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1 FROM public_inquiries WHERE 1 = 0"))
            connection.execute(text("SELECT 1 FROM browser_sessions WHERE 1 = 0"))
            connection.execute(text("SELECT 1 FROM password_resets WHERE 1 = 0"))
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}
