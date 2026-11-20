from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.core.database import SessionLocal
from datetime import datetime
import logging
import time

# Import agents and engines
from app.vision.service import vision_agent_service
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.inventory_agent.service import InventoryAgentService
from app.agents.demand_agent.service import DemandAgentService
from app.agents.procurement_agent.service import ProcurementAgentService
from app.agents.executive_agent.service import ExecutiveAgentService
from app.models.models import Product, WarehouseAgentRun, WarehouseDecision, PlatformSetting
from .service import OrchestratorAgentService

logger = logging.getLogger("orchestrator_scheduler")
logger.setLevel(logging.INFO)

def log_scheduler_run(db, agent_name, status, duration, records_processed=0):
    run = WarehouseAgentRun(
        agent_name=agent_name,
        execution_status=status,
        execution_time=duration,
        records_processed=records_processed,
        created_at=datetime.utcnow()
    )
    db.add(run)
    db.commit()

# Job 1: 08:00 - Vision Agent
def run_scheduled_vision():
    logger.info("[Scheduler] Triggering Vision Agent frame scan...")
    db = SessionLocal()
    start_time = time.time()
    try:
        vision_agent_service.single_frame_scan(db)
        log_scheduler_run(db, "Vision Agent (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info("[Scheduler] Vision Agent complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Vision Agent failed: {e}")
        log_scheduler_run(db, "Vision Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 2: 08:05 - Expiry Agent
def run_scheduled_expiry():
    logger.info("[Scheduler] Triggering Expiry Agent assessment...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = ExpiryAgentService(db)
        result = service.run_assessment()
        log_scheduler_run(db, "Expiry Agent (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info(f"[Scheduler] Expiry Agent complete: {result}")
    except Exception as e:
        logger.error(f"[Scheduler] Expiry Agent failed: {e}")
        log_scheduler_run(db, "Expiry Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 3: 08:10 - Promotion Agent
def run_scheduled_promotion():
    logger.info("[Scheduler] Triggering Promotion Agent generation...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = PromotionAgentService(db)
        service.generate_promotions()
        log_scheduler_run(db, "Promotion Agent (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info("[Scheduler] Promotion Agent complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Promotion Agent failed: {e}")
        log_scheduler_run(db, "Promotion Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 4: 08:15 - Inventory Agent
def run_scheduled_inventory():
    logger.info("[Scheduler] Triggering Inventory Agent optimization...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = InventoryAgentService(db)
        demand_service = DemandAgentService(db)
        products = db.query(Product).all()
        for p in products:
            demand_summary = None
            try:
                demand_summary = demand_service.get_demand_summary(p.id)
            except Exception:
                pass
            service.run_for_product(p.id, demand_summary)
        log_scheduler_run(db, "Inventory Agent (Scheduled)", "Success", time.time() - start_time, len(products))
        logger.info("[Scheduler] Inventory Agent complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Inventory Agent failed: {e}")
        log_scheduler_run(db, "Inventory Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 5: 08:20 - Demand Agent
def run_scheduled_demand():
    logger.info("[Scheduler] Triggering Demand Agent pipeline...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = DemandAgentService(db)
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(service.run_pipeline())
        loop.close()
        log_scheduler_run(db, "Demand Agent (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info("[Scheduler] Demand Agent complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Demand Agent failed: {e}")
        log_scheduler_run(db, "Demand Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 6: 08:25 - Procurement Agent
def run_scheduled_procurement():
    logger.info("[Scheduler] Triggering Procurement Agent evaluation...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = ProcurementAgentService(db)
        service.evaluate_inventory()
        log_scheduler_run(db, "Procurement Agent (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info("[Scheduler] Procurement Agent complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Procurement Agent failed: {e}")
        log_scheduler_run(db, "Procurement Agent (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 7: 08:30 - Warehouse Orchestrator (Conflict resolution + Incidents + Health check)
def run_scheduled_orchestrator():
    logger.info("[Scheduler] Triggering Central Warehouse Orchestrator...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = OrchestratorAgentService(db)
        res = service.run_orchestrated_pipeline()
        logger.info(f"[Scheduler] Warehouse Orchestrator complete: {res}")
    except Exception as e:
        logger.error(f"[Scheduler] Warehouse Orchestrator failed: {e}")
        log_scheduler_run(db, "Warehouse Orchestrator (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

# Job 8: 08:35 - Executive Summary & Insight of the Day
def run_scheduled_executive_summary():
    logger.info("[Scheduler] Triggering Executive Agent run cycle...")
    db = SessionLocal()
    start_time = time.time()
    try:
        service = ExecutiveAgentService(db)
        service.run_executive_cycle()
        # Generate insight of the day
        try:
            from app.services.llm_service import LLMService
            from app.models.models import InsightOfTheDay
            llm = LLMService(db)
            prompt = "Write a highly strategic 'Warehouse Insight of the Day' (1-2 sentences) reflecting the latest autonomous audit states."
            res = llm.generate_response(prompt, "You are a warehouse executive strategy AI.")
            insight_text = res.get("text", "Optimized replenishment cycles are projected to reduce total inventory carrying costs by 4% next week.")
            db.add(InsightOfTheDay(insight_text=insight_text))
            db.commit()
        except Exception as ex:
            logger.error(f"[Scheduler] LLM Insight failed: {ex}")
            
        log_scheduler_run(db, "Executive Summary (Scheduled)", "Success", time.time() - start_time, 1)
        logger.info("[Scheduler] Executive Agent run cycle complete.")
    except Exception as e:
        logger.error(f"[Scheduler] Executive Agent run cycle failed: {e}")
        log_scheduler_run(db, "Executive Summary (Scheduled)", "Failed", time.time() - start_time, 0)
    finally:
        db.close()

def setup_orchestrator_scheduler(scheduler: AsyncIOScheduler):
    """Binds all Phase 13 daily schedules to the shared application scheduler."""
    scheduler.add_job(run_scheduled_vision, 'cron', hour=8, minute=0)
    scheduler.add_job(run_scheduled_expiry, 'cron', hour=8, minute=5)
    scheduler.add_job(run_scheduled_promotion, 'cron', hour=8, minute=10)
    scheduler.add_job(run_scheduled_inventory, 'cron', hour=8, minute=15)
    scheduler.add_job(run_scheduled_demand, 'cron', hour=8, minute=20)
    scheduler.add_job(run_scheduled_procurement, 'cron', hour=8, minute=25)
    scheduler.add_job(run_scheduled_orchestrator, 'cron', hour=8, minute=30)
    scheduler.add_job(run_scheduled_executive_summary, 'cron', hour=8, minute=35)
    logger.info("[Scheduler] Setup complete: Phase 13 Daily Autonomous Execution Block (08:00 - 08:35).")
