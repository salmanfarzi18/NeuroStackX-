import time
import logging
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Product, WarehouseAgentRun, WarehouseDecision, PlatformSetting,
    AgentRegistry, WorkflowExecution, TaskQueue, OrchestratorApproval, OrchestratorMemory
)

# Import all agents
from app.vision.service import vision_agent_service
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.inventory_agent.service import InventoryAgentService
from app.agents.demand_agent.service import DemandAgentService
from app.agents.procurement_agent.service import ProcurementAgentService
from app.agents.executive_agent.service import ExecutiveAgentService

# Import orchestrator engines
from .conflict_engine import ConflictEngine
from .incident_engine import IncidentEngine
from .health_engine import HealthEngine
from .decision_engine import DecisionEngine

logger = logging.getLogger("orchestrator_agent")
logger.setLevel(logging.INFO)

class OrchestratorAgentService:
    def __init__(self, db: Session):
        self.db = db
        self.conflict_engine = ConflictEngine(db)
        self.incident_engine = IncidentEngine(db)
        self.health_engine = HealthEngine(db)
        self.decision_engine = DecisionEngine(db)

    def _log_agent_run(self, name: str, status: str, duration: float, count: int):
        """Logs the agent execution to database."""
        run = WarehouseAgentRun(
            agent_name=name,
            execution_status=status,
            execution_time=duration,
            records_processed=count,
            created_at=datetime.utcnow()
        )
        self.db.add(run)
        self.db.commit()

    def run_orchestrated_pipeline(self) -> dict:
        """
        Runs the full warehouse intelligence fleet sequentially, resolves conflicts,
        generates incidents, and updates warehouse health.
        """
        total_start = time.time()
        products = self.db.query(Product).all()
        prod_count = len(products)

        # 1. Vision Agent
        t0 = time.time()
        try:
            vision_agent_service.single_frame_scan(self.db)
            self._log_agent_run("Vision Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.warning(f"Vision frame scan failed: {e}")
            self._log_agent_run("Vision Agent", "Failed", time.time() - t0, 0)

        # 2. Expiry Agent
        t0 = time.time()
        try:
            expiry_service = ExpiryAgentService(self.db)
            expiry_service.run_assessment()
            self._log_agent_run("Expiry Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Expiry Agent failed: {e}")
            self._log_agent_run("Expiry Agent", "Failed", time.time() - t0, 0)

        # 3. Promotion Agent
        t0 = time.time()
        try:
            promo_service = PromotionAgentService(self.db)
            promo_service.generate_promotions()
            self._log_agent_run("Promotion Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Promotion Agent failed: {e}")
            self._log_agent_run("Promotion Agent", "Failed", time.time() - t0, 0)

        # 4. Inventory Agent
        t0 = time.time()
        try:
            inv_service = InventoryAgentService(self.db)
            demand_service = DemandAgentService(self.db)
            for p in products:
                # Get demand forecast/summary from database or service
                demand_summary = None
                try:
                    demand_summary = demand_service.get_demand_summary(p.id)
                except Exception:
                    pass
                inv_service.run_for_product(p.id, demand_summary)
            self._log_agent_run("Inventory Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Inventory Agent failed: {e}")
            self._log_agent_run("Inventory Agent", "Failed", time.time() - t0, 0)

        # 5. Demand Agent
        t0 = time.time()
        try:
            demand_service = DemandAgentService(self.db)
            # Run async pipeline in a synchronous block safely
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            if loop.is_running():
                # Avoid nesting loop conflicts
                import nest_asyncio
                nest_asyncio.apply()
            
            loop.run_until_complete(demand_service.run_pipeline())
            self._log_agent_run("Demand Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Demand Agent failed: {e}")
            self._log_agent_run("Demand Agent", "Failed", time.time() - t0, 0)

        # 6. Procurement Agent
        t0 = time.time()
        try:
            proc_service = ProcurementAgentService(self.db)
            proc_service.run_procurement_generation()
            self._log_agent_run("Procurement Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Procurement Agent failed: {e}")
            self._log_agent_run("Procurement Agent", "Failed", time.time() - t0, 0)

        # 7. Executive Agent
        t0 = time.time()
        try:
            exec_service = ExecutiveAgentService(self.db)
            exec_service.run_executive_cycle()
            self._log_agent_run("Executive Agent", "Success", time.time() - t0, prod_count)
        except Exception as e:
            logger.error(f"Executive Agent failed: {e}")
            self._log_agent_run("Executive Agent", "Failed", time.time() - t0, 0)

        # 8. Run Orchestrator Sub-Engines
        # Resolve Conflicts
        conflicts_count = 0
        for p in products:
            res = self.conflict_engine.resolve_conflicts(p.id)
            if res.get("conflict_resolved"):
                conflicts_count += 1

        # Generate Decisions
        decisions_count = self.decision_engine.generate_decisions()

        # Apply Autonomous Approvals based on PlatformSettings
        mode_setting = self.db.query(PlatformSetting).filter(PlatformSetting.setting_key == "autonomous_mode").first()
        mode = mode_setting.setting_value.upper() if mode_setting else "MANUAL"
        
        if mode in ["AUTONOMOUS", "SEMI_AUTONOMOUS"]:
            pending_decisions = self.db.query(WarehouseDecision).filter(WarehouseDecision.status == "Pending").all()
            for dec in pending_decisions:
                if mode == "AUTONOMOUS":
                    dec.status = "Approved"
                elif mode == "SEMI_AUTONOMOUS" and dec.priority in ["P4", "P5", "P6", "P7"]:
                    # Semi-autonomous auto-approves Medium/Low level decisions
                    dec.status = "Approved"
            self.db.commit()

        # Generate Incidents
        incidents_count = self.incident_engine.generate_incidents()

        # Calculate Health
        health_results = self.health_engine.calculate_health()

        total_duration = time.time() - total_start
        self._log_agent_run("Warehouse Orchestrator", "Success", total_duration, prod_count)

        return {
            "execution_status": "Success",
            "duration_seconds": round(total_duration, 2),
            "conflicts_resolved": conflicts_count,
            "decisions_generated": decisions_count,
            "incidents_logged": incidents_count,
            "health": health_results
        }

    # ==========================================
    # PHASE 14 AUTONOMOUS ORCHESTRATOR UPGRADE
    # ==========================================

    def register_agents(self):
        """Seeds the 11 warehouse agents in the registry."""
        agents = [
            "Inventory Agent", "Vision Agent", "Fast Moving Agent", "Slow Moving Agent",
            "Expiry Agent", "Promotion Agent", "Procurement Agent", "Cost Agent",
            "Executive Agent", "Recommendation Agent", "Digital Twin Agent"
        ]
        for name in agents:
            existing = self.db.query(AgentRegistry).filter(AgentRegistry.agent_name == name).first()
            if not existing:
                new_agent = AgentRegistry(
                    agent_name=name,
                    status="Idle",
                    health=100.0,
                    success_rate=100.0,
                    queue_size=0,
                    total_runs=0,
                    successful_runs=0,
                    created_at=datetime.utcnow()
                )
                self.db.add(new_agent)
        self.db.commit()

    def update_registry_queues(self):
        """Updates the live queue count for each registered agent."""
        agents = self.db.query(AgentRegistry).all()
        for agent in agents:
            count = self.db.query(TaskQueue).filter(
                TaskQueue.agent_name == agent.agent_name,
                TaskQueue.status.in_(["queued", "paused_approval", "running"])
            ).count()
            agent.queue_size = count
        self.db.commit()

    def publish_event(self, event_type: str, payload: dict) -> dict:
        """Publishes an event to the internal Event Bus."""
        # Make sure agents are registered first
        self.register_agents()
        
        from app.agents.orchestrator_agent.event_bus import event_bus
        workflow = event_bus.publish(self.db, event_type, payload)
        
        # After triggering, update queue size registry metrics
        self.update_registry_queues()
        
        return workflow

    def get_orchestrator_analytics(self) -> dict:
        """Compiles KPIs for the Autonomous Orchestration Center."""
        # 1. Workflow counts
        active_workflows = self.db.query(WorkflowExecution).filter(WorkflowExecution.status.in_(["Pending", "Running", "Paused"])).count()
        completed_workflows = self.db.query(WorkflowExecution).filter(WorkflowExecution.status == "Completed").count()
        failed_workflows = self.db.query(WorkflowExecution).filter(WorkflowExecution.status == "Failed").count()

        # 2. Avg execution duration (completed workflows)
        completed_list = self.db.query(WorkflowExecution).filter(WorkflowExecution.status == "Completed").all()
        durations = []
        for wf in completed_list:
            if wf.finished_at and wf.started_at:
                durations.append((wf.finished_at - wf.started_at).total_seconds())
        avg_duration = round(sum(durations) / len(durations), 2) if durations else 0.0

        # 3. Retry stats
        all_tasks = self.db.query(TaskQueue).all()
        total_retries = sum(t.retry_count for t in all_tasks)

        # 4. Approvals pending
        pending_approvals = self.db.query(OrchestratorApproval).filter(OrchestratorApproval.status == "Pending").count()

        # 5. Agent utilization (runs count / total runs)
        agents = self.db.query(AgentRegistry).all()
        agent_utilization = []
        for a in agents:
            agent_utilization.append({
                "agent_name": a.agent_name,
                "total_runs": a.total_runs,
                "health": a.health,
                "success_rate": a.success_rate,
                "status": a.status,
                "queue_size": a.queue_size
            })

        # 6. Task throughput (completed tasks per minute in last hour)
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        completed_tasks_count = self.db.query(TaskQueue).filter(
            TaskQueue.status == "completed",
            TaskQueue.finished_at >= one_hour_ago
        ).count()
        throughput_tpm = round(completed_tasks_count / 60.0, 3)

        return {
            "active_workflows": active_workflows,
            "completed_workflows": completed_workflows,
            "failed_workflows": failed_workflows,
            "average_workflow_duration": avg_duration,
            "total_retries": total_retries,
            "pending_approvals": pending_approvals,
            "task_throughput_tpm": throughput_tpm,
            "agent_utilization": agent_utilization
        }
