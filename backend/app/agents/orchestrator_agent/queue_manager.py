import time
import json
import logging
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.models import (
    WorkflowExecution, TaskQueue, OrchestratorApproval, OrchestratorMemory,
    WarehouseIncident, Product, Recommendation
)

# Import all agent services
from app.vision.service import vision_agent_service
from app.agents.inventory_agent.service import InventoryAgentService
from app.agents.fast_moving_agent.service import FastMovingAgentService
from app.agents.slow_moving_agent.service import SlowMovingAgentService
from app.agents.expiry_agent.service import ExpiryAgentService
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.procurement_agent.service import ProcurementAgentService
from app.agents.cost_agent.service import CostAgentService
from app.agents.executive_agent.service import ExecutiveAgentService
from app.agents.digital_twin_agent.service import DigitalTwinService

logger = logging.getLogger("orchestrator_queue_manager")
logger.setLevel(logging.INFO)

class RecommendationAgentService:
    def __init__(self, db: Session):
        self.db = db
    def run(self):
        pending_count = self.db.query(Recommendation).filter(Recommendation.action_status == "pending").count()
        logger.info(f"[Recommendation Agent] Audit complete. Pending count: {pending_count}")
        return {"status": "success", "pending_count": pending_count}

class QueueManager:
    def process_workflow_sync(self, workflow_id: str):
        """Synchronous wrapper for running in background thread."""
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.process_workflow_async(workflow_id))
        loop.close()

    async def process_workflow_async(self, workflow_id: str):
        """Asynchronously runs the tasks in a workflow sequentially, handling errors and approvals."""
        db = SessionLocal()
        try:
            workflow = db.query(WorkflowExecution).filter(WorkflowExecution.id == workflow_id).first()
            if not workflow:
                logger.error(f"Workflow {workflow_id} not found in DB.")
                return

            if workflow.status in ["Completed", "Failed", "Cancelled"]:
                logger.info(f"Workflow {workflow_id} is already in terminal state: {workflow.status}")
                return

            workflow.status = "Running"
            db.commit()

            # Retrieve all tasks for this workflow ordered by creation (which matches steps order)
            tasks = db.query(TaskQueue).filter(TaskQueue.workflow_id == workflow_id).all()
            
            # Map execution steps for live status tracking
            try:
                steps_log = json.loads(workflow.execution_steps)
            except Exception:
                steps_log = []

            for idx, task in enumerate(tasks):
                if task.status == "completed":
                    continue
                
                # Check if this task is paused waiting for approval
                if task.status == "paused_approval":
                    # Check if approval has been responded to
                    approval = db.query(OrchestratorApproval).filter(
                        OrchestratorApproval.task_id == task.id,
                        OrchestratorApproval.status == "Approved"
                    ).first()
                    if approval:
                        # Resuming execution! Update status and proceed.
                        logger.info(f"Approval received for task {task.id}. Resuming workflow execution.")
                        task.status = "completed"
                        task.finished_at = datetime.utcnow()
                        db.commit()
                        
                        # Update workflow steps log
                        for step in steps_log:
                            if step["agent_name"] == task.agent_name:
                                step["status"] = "completed"
                                step["finished_at"] = datetime.utcnow().isoformat()
                        workflow.execution_steps = json.dumps(steps_log)
                        db.commit()
                        continue
                    else:
                        # Still pending approval. Pause workflow.
                        workflow.status = "Paused"
                        db.commit()
                        logger.info(f"Workflow {workflow_id} remains paused waiting for approval of task {task.id}.")
                        return

                # Before running the agent, check if we need to pause for approval!
                # For Phase 14, Procurement Agent (POs), Promotion Agent (Campaigns),
                # Expiry Agent (Disposals), Inventory Agent (Adjustments) require approvals
                if self._needs_approval_gate(task.agent_name) and not self._has_approval_record(db, task.id):
                    # Pause task for approval
                    task.status = "paused_approval"
                    workflow.status = "Paused"
                    
                    # Create approval request
                    approval_summary = f"Approval required for {task.agent_name} actions under Workflow {workflow_id}."
                    approval = OrchestratorApproval(
                        workflow_id=workflow_id,
                        task_id=task.id,
                        action_type=self._get_action_type(task.agent_name),
                        summary=approval_summary,
                        status="Pending",
                        created_at=datetime.utcnow()
                    )
                    db.add(approval)
                    db.commit()
                    
                    # Update workflow steps log
                    for step in steps_log:
                        if step["agent_name"] == task.agent_name:
                            step["status"] = "paused_approval"
                    workflow.execution_steps = json.dumps(steps_log)
                    db.commit()
                    
                    logger.info(f"Task {task.id} ({task.agent_name}) paused for Approval. Workflow {workflow_id} Paused.")
                    return

                # Execute the agent
                task.status = "running"
                task.started_at = datetime.utcnow()
                db.commit()
                
                # Update steps log
                for step in steps_log:
                    if step["agent_name"] == task.agent_name:
                        step["status"] = "running"
                        step["started_at"] = datetime.utcnow().isoformat()
                workflow.execution_steps = json.dumps(steps_log)
                db.commit()

                success = False
                error_msg = None
                start_time = time.time()

                # Update registry status
                self._update_agent_registry(db, task.agent_name, "Running", current_task=f"Executing in {workflow_id}")

                try:
                    logger.info(f"Running agent: {task.agent_name} for task {task.id}")
                    self._execute_agent_logic(db, task.agent_name, task.payload)
                    success = True
                except Exception as ex:
                    error_msg = str(ex)
                    logger.error(f"Error executing agent {task.agent_name}: {ex}")

                duration = time.time() - start_time
                task.finished_at = datetime.utcnow()

                if success:
                    task.status = "completed"
                    task.retry_count = 0
                    db.commit()
                    
                    # Record Agent Memory
                    self._record_memory(db, task.agent_name, "execution", f"Successfully executed step in {workflow_id}.", "Success", duration)
                    
                    # Update Registry stats
                    self._update_agent_registry_stats(db, task.agent_name, True, duration)
                    
                    # Update workflow steps log
                    for step in steps_log:
                        if step["agent_name"] == task.agent_name:
                            step["status"] = "completed"
                            step["finished_at"] = datetime.utcnow().isoformat()
                    workflow.execution_steps = json.dumps(steps_log)
                    db.commit()
                else:
                    task.retry_count += 1
                    db.commit()
                    
                    # Record failure memory
                    self._record_memory(db, task.agent_name, "failure", f"Failed step in {workflow_id}. Error: {error_msg}", "Failed", duration)

                    if task.retry_count <= task.max_retries:
                        # Attempt retry: keep status as queued to run again
                        task.status = "queued"
                        task.error_message = f"Attempt {task.retry_count} failed: {error_msg}"
                        db.commit()
                        logger.info(f"Task {task.id} failed, scheduled for retry ({task.retry_count}/{task.max_retries})")
                        
                        # Re-trigger workflow processing loop
                        db.close()
                        await asyncio.sleep(1) # Small pause
                        await self.process_workflow_async(workflow_id)
                        return
                    else:
                        task.status = "failed"
                        task.error_message = f"Max retries exhausted. Error: {error_msg}"
                        db.commit()
                        
                        # Update registry stats
                        self._update_agent_registry_stats(db, task.agent_name, False, duration)
                        
                        # Update workflow steps log
                        for step in steps_log:
                            if step["agent_name"] == task.agent_name:
                                step["status"] = "failed"
                                step["finished_at"] = datetime.utcnow().isoformat()
                                step["error"] = error_msg
                        workflow.execution_steps = json.dumps(steps_log)
                        
                        # Set workflow to Failed
                        workflow.status = "Failed"
                        workflow.finished_at = datetime.utcnow()
                        db.commit()

                        # NOTIFY Executive Agent of failure via Incident log
                        incident = WarehouseIncident(
                            incident_type="AGENT_FAILURE",
                            severity="CRITICAL",
                            description=f"Agent '{task.agent_name}' failed in workflow {workflow_id} after {task.max_retries} retries. Error: {error_msg}",
                            recommended_action=f"Restart workflow {workflow_id} or manually verify {task.agent_name} service configuration.",
                            status="Active",
                            created_at=datetime.utcnow()
                        )
                        db.add(incident)
                        db.commit()
                        
                        logger.error(f"Workflow {workflow_id} Failed due to agent {task.agent_name} failure.")
                        return

            # All tasks completed successfully!
            workflow.status = "Completed"
            workflow.finished_at = datetime.utcnow()
            db.commit()
            logger.info(f"Workflow {workflow_id} Completed successfully.")

        except Exception as e:
            logger.error(f"Unexpected error processing workflow {workflow_id}: {e}")
        finally:
            db.close()

    def _needs_approval_gate(self, agent_name: str) -> bool:
        """Determines if the agent actions require manual approval under Phase 14."""
        return agent_name in ["Procurement Agent", "Promotion Agent", "Expiry Agent", "Inventory Agent"]

    def _has_approval_record(self, db: Session, task_id: str) -> bool:
        """Checks if an approval record already exists for the task."""
        return db.query(OrchestratorApproval).filter(OrchestratorApproval.task_id == task_id).first() is not None

    def _get_action_type(self, agent_name: str) -> str:
        mapping = {
            "Procurement Agent": "PURCHASE_ORDER",
            "Promotion Agent": "PROMOTION",
            "Expiry Agent": "PRODUCT_DISPOSAL",
            "Inventory Agent": "INVENTORY_ADJUSTMENT"
        }
        return mapping.get(agent_name, "INVENTORY_ADJUSTMENT")

    def _execute_agent_logic(self, db: Session, agent_name: str, payload_str: str):
        """Executes corresponding business logic for each agent type."""
        payload = {}
        if payload_str:
            try:
                payload = json.loads(payload_str)
            except Exception:
                pass

        if agent_name == "Vision Agent":
            vision_agent_service.single_frame_scan(db)
        
        elif agent_name == "Inventory Agent":
            service = InventoryAgentService(db)
            products = db.query(Product).all()
            for p in products:
                service.run_for_product(p.id)
                
        elif agent_name == "Fast Moving Agent":
            service = FastMovingAgentService(db)
            service.run_analysis()
            
        elif agent_name == "Slow Moving Agent":
            service = SlowMovingAgentService(db)
            products = db.query(Product).all()
            for p in products:
                service.run_for_product(p.id)
                
        elif agent_name == "Expiry Agent":
            service = ExpiryAgentService(db)
            service.run_assessment()
            
        elif agent_name == "Promotion Agent":
            service = PromotionAgentService(db)
            service.generate_promotions()
            
        elif agent_name == "Procurement Agent":
            service = ProcurementAgentService(db)
            service.run_procurement_generation()
            
        elif agent_name == "Cost Agent":
            service = CostAgentService(db)
            products = db.query(Product).all()
            for p in products:
                service.run_for_product(p.id)
                
        elif agent_name == "Executive Agent":
            service = ExecutiveAgentService(db)
            service.run_executive_cycle()
            
        elif agent_name == "Recommendation Agent":
            service = RecommendationAgentService(db)
            service.run()
            
        elif agent_name == "Digital Twin Agent":
            service = DigitalTwinService(db)
            service.initialize_racks_and_zones()
            service.health_engine.calculate_health()
        
        else:
            raise ValueError(f"Unknown agent type: {agent_name}")

    def _update_agent_registry(self, db: Session, agent_name: str, status: str, current_task: str = None):
        """Updates agent running status in the registry."""
        from app.models.models import AgentRegistry
        agent = db.query(AgentRegistry).filter(AgentRegistry.agent_name == agent_name).first()
        if agent:
            agent.status = status
            agent.current_task = current_task
            db.commit()

    def _update_agent_registry_stats(self, db: Session, agent_name: str, success: bool, duration: float):
        """Updates runtime average metrics in the registry."""
        from app.models.models import AgentRegistry
        agent = db.query(AgentRegistry).filter(AgentRegistry.agent_name == agent_name).first()
        if agent:
            agent.status = "Idle"
            agent.current_task = None
            agent.last_run = datetime.utcnow()
            
            # Recalculate average execution time
            total_runs = agent.total_runs + 1
            agent.total_runs = total_runs
            agent.average_execution_time = round(
                ((agent.average_execution_time * (total_runs - 1)) + duration) / total_runs, 2
            )
            
            if success:
                agent.successful_runs += 1
            
            agent.success_rate = round((agent.successful_runs / total_runs) * 100, 2)
            
            # Recalculate Health based on success rate
            agent.health = agent.success_rate
            db.commit()

    def _record_memory(self, db: Session, agent_name: str, action_type: str, summary: str, outcome: str, duration: float):
        """Records agent decisions/runs into orchestrator memory."""
        memory = OrchestratorMemory(
            agent_name=agent_name,
            action_type=action_type,
            summary=summary,
            outcome=outcome,
            impact_score=0.9 if outcome == "Success" else 0.1,
            duration=duration,
            created_at=datetime.utcnow()
        )
        db.add(memory)
        db.commit()

# Global Queue Manager instance
queue_manager = QueueManager()
