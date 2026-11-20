from fastapi import FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base, is_sqlite
from app.models import models
from app.routers import (
    auth, users, products, suppliers, inventory, sales, expenses, dashboard, forecast,
    inventory_agent, cost_agent, risk_agent, slow_moving_agent,
    orchestrator, executive_agent, procurement_agent, ai_assistant, registration,
    demo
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
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.core.database import SessionLocal
from app.agents.demand_agent.service import DemandAgentService
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.executive_agent.service import ExecutiveAgentService
from app.agents.fast_moving_agent.service import FastMovingAgentService
from app.agents.procurement_agent.service import ProcurementAgentService

# Attempt table creation on import/startup
try:
    if is_sqlite:
        from sqlalchemy import event
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    Base.metadata.create_all(bind=engine)
except Exception as e:
    print(f"Warning: Tables creation failed on startup. DB server might be offline or schema already exists. Error: {e}")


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
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)
import os
from fastapi.staticfiles import StaticFiles

captures_dir = os.path.join(os.path.dirname(__file__), "vision", "captures")
os.makedirs(captures_dir, exist_ok=True)
app.mount("/api/vision/captures", StaticFiles(directory=captures_dir), name="vision_captures")

# Set CORS origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins
    allow_credentials=False, # Must be false when origin is *
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(products.router, prefix=settings.API_V1_STR)
app.include_router(suppliers.router, prefix=settings.API_V1_STR)
app.include_router(inventory.router, prefix=settings.API_V1_STR)
app.include_router(sales.router, prefix=settings.API_V1_STR)
app.include_router(expenses.router, prefix=settings.API_V1_STR)
app.include_router(dashboard.router, prefix=settings.API_V1_STR)
app.include_router(forecast.router, prefix=settings.API_V1_STR)
app.include_router(registration.router, prefix=settings.API_V1_STR)
app.include_router(iot_router, prefix=settings.API_V1_STR)
app.include_router(demo.router, prefix=settings.API_V1_STR)

# Month 4 Agent Routers
app.include_router(inventory_agent.router)
app.include_router(cost_agent.router)
app.include_router(orchestrator.router)
app.include_router(risk_agent.router)
app.include_router(slow_moving_agent.router)
app.include_router(expiry_agent_router.router)
app.include_router(fast_moving_agent_router.router)
app.include_router(vision_router.router)
app.include_router(executive_agent.router, prefix="/api/agents/executive", tags=["Executive Agent"])
app.include_router(procurement_agent.router, prefix="/api/agents/procurement", tags=["Procurement Agent"])
app.include_router(ai_assistant.router, prefix=settings.API_V1_STR)
app.include_router(promotion_agent_router.router)
app.include_router(orchestrator_agent_router.router)
app.include_router(digital_twin_agent_router.router)
app.include_router(predictive_intelligence_router)
app.include_router(shared_memory_router)
app.include_router(enterprise_router)
app.include_router(network_router)
app.include_router(business_intelligence_router)

# NeuroStackX v2.0 – Executive Brain (Sprint 1)
app.include_router(executive_brain_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 2 - Planning)
app.include_router(executive_brain_planning_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 3 - Execution)
app.include_router(executive_brain_execution_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 4 - Reflection)
app.include_router(executive_brain_reflection_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 5 - Learning)
app.include_router(executive_brain_learning_router, prefix=settings.API_V1_STR)

# NeuroStackX v2.0 - Executive Brain (Sprint 6 - MACF)
app.include_router(executive_brain_collaboration_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 7 - Governance)
app.include_router(executive_brain_governance_router)

# NeuroStackX v2.0 - Executive Brain (Sprint 8 - CAEO)
app.include_router(executive_brain_autonomous_router)

# NeuroStackX v2.0 - Executive Brain Certification
app.include_router(executive_brain_certification_router)

# NeuroStackX Test Lab (NTL)
app.include_router(test_lab_router, prefix=settings.API_V1_STR)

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
    try:
        from app.iot.device_manager import bootstrap_devices
        from app.iot.simulation_engine import SimulationEngine
        db = SessionLocal()
        bootstrap_devices(db)
        db.close()
        SimulationEngine.start()
        print("[IoT Startup] Devices bootstrapped and Simulation Engine started.")
    except Exception as e:
        print(f"[IoT Startup] Device bootstrap/simulation start failed: {e}")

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
    # Trigger uvicorn worker reload with file change
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "phase": "Phase 18 - Enterprise Business Intelligence Platform",
        "agentic_ready": True
    }
