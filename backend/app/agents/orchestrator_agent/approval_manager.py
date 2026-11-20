import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import OrchestratorApproval, TaskQueue, WorkflowExecution

logger = logging.getLogger("orchestrator_approval_manager")
logger.setLevel(logging.INFO)

class ApprovalManager:
    def __init__(self, db: Session):
        self.db = db

    def respond_to_approval(self, approval_id: int, action: str, user_id: int, rejection_reason: str = None) -> dict:
        """
        Processes user response (Approve/Reject) on a pending action.
        If Approved, transitions the approval to Approved and triggers the queue manager to resume the workflow.
        If Rejected, transitions to Rejected, sets the task and workflow to failed.
        """
        approval = self.db.query(OrchestratorApproval).filter(OrchestratorApproval.id == approval_id).first()
        if not approval:
            raise ValueError(f"Approval request {approval_id} not found.")

        if approval.status != "Pending":
            raise ValueError(f"Approval request {approval_id} is already in {approval.status} status.")

        action = action.upper()
        if action not in ["APPROVED", "REJECTED"]:
            raise ValueError("Action must be APPROVED or REJECTED.")

        # Update approval record
        approval.status = action.capitalize() # Approved or Rejected
        approval.approved_by_id = user_id
        approval.approved_at = datetime.utcnow()
        if rejection_reason:
            approval.rejection_reason = rejection_reason
        self.db.commit()

        # Retrieve related task
        task = self.db.query(TaskQueue).filter(TaskQueue.id == approval.task_id).first()
        if not task:
            logger.error(f"Task {approval.task_id} not found for approval {approval_id}.")
            return {"status": approval.status, "message": "Approval updated, but associated task was not found."}

        workflow = self.db.query(WorkflowExecution).filter(WorkflowExecution.id == approval.workflow_id).first()

        if action == "APPROVED":
            logger.info(f"Approval {approval_id} approved. Resuming task {task.id} in workflow {workflow.id}")
            # Update task status to queued so the Queue Manager picks it up and runs the agent logic
            # (or we let the Queue Manager see it is Approved and complete it. In queue_manager.py, we handled
            #  task.status == 'paused_approval': if approval status is Approved, mark task completed and continue).
            # So here we set task.status back to queued or running, and trigger workflow execution!
            # Let's set task status to queued and workflow to Pending/Running so it resumes.
            task.status = "queued"
            if workflow:
                workflow.status = "Running"
            self.db.commit()

            # Trigger workflow execution asynchronously
            from app.agents.orchestrator_agent.queue_manager import queue_manager
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(queue_manager.process_workflow_async(workflow.id))
                else:
                    loop.run_until_complete(queue_manager.process_workflow_async(workflow.id))
            except Exception as e:
                logger.warning(f"Failed to dispatch workflow asynchronously on approval resume: {e}")
                # Fallback: run in background thread
                import threading
                threading.Thread(target=queue_manager.process_workflow_sync, args=(workflow.id,)).start()

            # Update approval status to Executed after execution resumes
            approval.status = "Executed"
            self.db.commit()

        else: # REJECTED
            logger.info(f"Approval {approval_id} rejected. Failing task {task.id} in workflow {workflow.id}")
            task.status = "failed"
            task.error_message = f"Approval rejected by user {user_id}. Reason: {rejection_reason}"
            task.finished_at = datetime.utcnow()
            
            if workflow:
                workflow.status = "Failed"
                workflow.finished_at = datetime.utcnow()
                
                # Update steps log to reflect rejection
                try:
                    import json
                    steps_log = json.loads(workflow.execution_steps)
                    for step in steps_log:
                        if step["agent_name"] == task.agent_name:
                            step["status"] = "failed"
                            step["error"] = f"Rejected: {rejection_reason}"
                            step["finished_at"] = datetime.utcnow().isoformat()
                    workflow.execution_steps = json.dumps(steps_log)
                except Exception as log_ex:
                    logger.error(f"Error updating workflow steps log: {log_ex}")
            
            self.db.commit()

        # Update Agent registry queue sizes
        try:
            from app.agents.orchestrator_agent.service import OrchestratorAgentService
            orch_service = OrchestratorAgentService(self.db)
            orch_service.update_registry_queues()
        except Exception as q_ex:
            logger.error(f"Error updating agent queues: {q_ex}")

        return {
            "status": approval.status,
            "workflow_id": approval.workflow_id,
            "task_id": approval.task_id,
            "message": f"Approval {approval_id} processed as {approval.status}."
        }
