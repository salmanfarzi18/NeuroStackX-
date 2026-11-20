import uuid
import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import WorkflowExecution, TaskQueue

logger = logging.getLogger("orchestrator_planner")
logger.setLevel(logging.INFO)

# Define static/configurable workflow templates
WORKFLOW_TEMPLATES = {
    "Vision Detection": {
        "description": "Triggered by camera/barcode/OCR updates. Audits shelf state and runs full downstream checks.",
        "steps": ["Vision Agent", "Inventory Agent", "Demand Agent", "Expiry Agent", "Promotion Agent", "Executive Agent"]
    },
    "Low Stock": {
        "description": "Triggered by low stock or high demand. Procures items and estimates cost impact.",
        "steps": ["Fast Moving Agent", "Procurement Agent", "Cost Agent", "Executive Agent"]
    },
    "Expiry": {
        "description": "Triggered by expiry alerts. Designs markdown promotions for shelf clearance.",
        "steps": ["Expiry Agent", "Promotion Agent", "Executive Agent"]
    },
    "New Batch Processing": {
        "description": "Processes new incoming batches in the warehouse digital twin.",
        "steps": ["Inventory Agent", "Digital Twin Agent"]
    },
    "Promotion Execution": {
        "description": "Orchestrates active promotion campaigns.",
        "steps": ["Promotion Agent", "Fast Moving Agent"]
    },
    "Promotion Analysis": {
        "description": "Evaluates ROI of finished promotions.",
        "steps": ["Promotion Agent", "Cost Agent"]
    },
    "Replenishment Processing": {
        "description": "Processes completed purchases and updates rack mappings.",
        "steps": ["Procurement Agent", "Inventory Agent", "Digital Twin Agent"]
    },
    "Inventory Audit": {
        "description": "Performs spatial optimizations on updated inventory.",
        "steps": ["Inventory Agent", "Digital Twin Agent"]
    }
}

# Event to Template Mapping
EVENT_MAPPING = {
    # Vision
    "PRODUCT_DETECTED": "Vision Detection",
    "CAMERA_DETECTED": "Vision Detection",
    "BARCODE_SCANNED": "Vision Detection",
    "OCR_COMPLETED": "Vision Detection",
    # Stock / Demand
    "STOCK_LOW": "Low Stock",
    "STOCK_OUT": "Low Stock",
    "HIGH_DEMAND": "Low Stock",
    # Expiry
    "EXPIRY_ALERT": "Expiry",
    # Other Events
    "NEW_BATCH": "New Batch Processing",
    "PROMOTION_STARTED": "Promotion Execution",
    "PROMOTION_FINISHED": "Promotion Analysis",
    "PURCHASE_COMPLETED": "Replenishment Processing",
    "INVENTORY_UPDATED": "Inventory Audit"
}

# Event Priority Mapping
EVENT_PRIORITIES = {
    "STOCK_OUT": "Critical",
    "EXPIRY_ALERT": "High",
    "STOCK_LOW": "High",
    "HIGH_DEMAND": "High",
    "NEW_BATCH": "Medium",
    "PRODUCT_DETECTED": "Medium",
    "PURCHASE_COMPLETED": "Medium",
    "INVENTORY_UPDATED": "Medium",
    "PROMOTION_STARTED": "Low",
    "PROMOTION_FINISHED": "Low",
    "CAMERA_DETECTED": "Low",
    "BARCODE_SCANNED": "Low",
    "OCR_COMPLETED": "Low"
}

class AIPlanner:
    def __init__(self, db: Session):
        self.db = db

    def plan_workflow(self, event_type: str, payload: dict) -> dict:
        """
        Dynamically selects workflow template based on the event,
        creates the WorkflowExecution and TaskQueue records in the database,
        and triggers background queue processing.
        """
        # Determine template
        template_name = EVENT_MAPPING.get(event_type, "Inventory Audit")
        template = WORKFLOW_TEMPLATES.get(template_name)
        
        # Determine priority
        priority = EVENT_PRIORITIES.get(event_type, "Medium")

        # Generate unique workflow ID
        workflow_id = f"WF-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        logger.info(f"Planning workflow {workflow_id} ({template_name}) for event {event_type}")

        # Construct steps metadata
        steps_log = []
        for idx, agent in enumerate(template["steps"]):
            steps_log.append({
                "step_index": idx + 1,
                "agent_name": agent,
                "status": "queued",
                "started_at": None,
                "finished_at": None,
                "error": None
            })

        # 1. Create Workflow Execution
        wf_exec = WorkflowExecution(
            id=workflow_id,
            template_name=template_name,
            trigger_event=event_type,
            status="Pending",
            execution_steps=json.dumps(steps_log),
            created_at=datetime.utcnow()
        )
        self.db.add(wf_exec)
        self.db.flush() # Populate workflow ID for foreign keys

        # 2. Add tasks to Task Queue
        task_records = []
        for idx, agent in enumerate(template["steps"]):
            task_id = f"TSK-{uuid.uuid4().hex[:8].upper()}"
            task = TaskQueue(
                id=task_id,
                workflow_id=workflow_id,
                agent_name=agent,
                priority=priority,
                status="queued",
                retry_count=0,
                max_retries=3,
                payload=json.dumps(payload),
                created_at=datetime.utcnow()
            )
            self.db.add(task)
            task_records.append(task)
        
        self.db.commit()

        # Update Agent registry queue sizes
        try:
            from app.agents.orchestrator_agent.service import OrchestratorAgentService
            orch_service = OrchestratorAgentService(self.db)
            orch_service.update_registry_queues()
        except Exception as q_ex:
            logger.error(f"Error updating agent queues: {q_ex}")

        # 3. Trigger worker process
        # Import dynamically to avoid circular dependencies
        from app.agents.orchestrator_agent.queue_manager import queue_manager
        import asyncio
        
        try:
            # Check if event loop is already running (FastAPI thread)
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Run background task
                loop.create_task(queue_manager.process_workflow_async(workflow_id))
            else:
                loop.run_until_complete(queue_manager.process_workflow_async(workflow_id))
        except Exception as e:
            logger.warning(f"Asynchronous dispatch failed (running synchronously or fallback): {e}")
            # Synchronous fallback if no event loop exists (e.g. CLI validation)
            import threading
            threading.Thread(target=queue_manager.process_workflow_sync, args=(workflow_id,)).start()

        return {
            "workflow_id": workflow_id,
            "template_name": template_name,
            "status": "Pending",
            "steps": template["steps"]
        }
