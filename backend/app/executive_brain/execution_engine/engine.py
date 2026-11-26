"""
Execution Engine - Sprint 3
Orchestrates the safe execution of tasks by interacting with the Task Scheduler, Agent Runtime, and Result Aggregator.
"""
import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session, sessionmaker

from app.models.eb_models import EBExecution

from ..agent_runtime.adaptors import get_adaptor
from ..task_scheduler.scheduler import TaskScheduler
from ..result_aggregator.aggregator import ResultAggregator
from ..event_bus_integration import EBEventBus
from ..execution_context.context import ContextStore
from ..schemas.context_schemas import ContextStatus

logger = logging.getLogger("executive_brain.execution_engine")


class ExecutionEngine:
    """
    Main runner for Execution Plans.
    Ensures safe mode is respected, handles parallel tasks asynchronously, and aggregates results.
    """

    def __init__(self, safe_mode: bool = True):
        self.safe_mode = safe_mode
        self._active_executions: Dict[str, asyncio.Task] = {}
        # In-memory result store for sprint 3
        self._execution_results: Dict[str, Dict[str, Any]] = {}

    async def execute_plan(
        self,
        plan_dict: Dict[str, Any],
        context_id: str,
        execution_sessions: sessionmaker[Session] | None = None,
    ) -> str:
        """
        Starts the execution of a plan in the background.
        Returns the execution_id immediately.
        """
        execution_id = str(uuid.uuid4())
        if execution_sessions is not None:
            with execution_sessions.begin() as db:
                db.add(EBExecution(
                    execution_id=execution_id,
                    plan_id=plan_dict["plan_id"],
                    goal_id=plan_dict["goal_id"],
                    status="running",
                    start_time=datetime.utcnow(),
                    safe_mode=self.safe_mode,
                ))
        
        # Publish start event
        EBEventBus.publish_execution_started(
            execution_id=execution_id,
            plan_id=plan_dict.get("plan_id"),
            goal_id=plan_dict.get("goal_id")
        )
        
        # Update context
        ctx = ContextStore.instance().get(context_id)
        if ctx:
            ctx.status = ContextStatus.EXECUTING
            ctx.execution_id = execution_id
            ctx.add_history("execution_started", "system", f"Started execution {execution_id} in Safe Mode.")

        # Spawn background task
        task = asyncio.create_task(self._run_loop(execution_id, plan_dict, context_id, execution_sessions))
        self._active_executions[execution_id] = task
        
        return execution_id

    async def _run_loop(
        self,
        execution_id: str,
        plan_dict: Dict[str, Any],
        context_id: str,
        execution_sessions: sessionmaker[Session] | None,
    ) -> None:
        """
        The core execution loop resolving DAG dependencies.
        """
        scheduler = TaskScheduler(plan_dict.get("tasks", []))
        task_results: List[Dict[str, Any]] = []
        
        try:
            while not scheduler.is_plan_completed() and not scheduler.is_plan_failed():
                ready_tasks = scheduler.get_ready_tasks()
                
                if not ready_tasks:
                    # Deadlock prevention
                    if not scheduler.running_tasks:
                        raise RuntimeError("Task dependencies could not be resolved.")
                    await asyncio.sleep(0.5)
                    continue

                # Run parallel batch
                batch_coros = []
                for t in ready_tasks:
                    scheduler.mark_running(t["task_id"])
                    batch_coros.append(self._execute_single_task(execution_id, t, context_id))
                
                # Await batch (handles parallel execution natively via gather)
                batch_results = await asyncio.gather(*batch_coros)
                
                # Process results
                for t, res in zip(ready_tasks, batch_results):
                    task_id = t["task_id"]
                    if res.get("status") == "completed":
                        scheduler.mark_completed(task_id)
                        task_results.append({
                            "task_id": task_id,
                            "agent": t.get("assigned_agent", "unknown"),
                            "status": "completed",
                            "result": res
                        })
                    else:
                        scheduler.mark_failed(task_id)
                        logger.error(f"Execution {execution_id} failed on task {task_id}.")
                        task_results.append({
                            "task_id": task_id,
                            "agent": t.get("assigned_agent", "unknown"),
                            "status": "failed",
                            "result": res
                        })
                        break # Fail fast for Sprint 3
                        
            # Finalize
            if scheduler.is_plan_failed():
                status = "failed"
                # Keep the error in the results so we know why it failed
                aggregated = {"failed_task_results": task_results}
            else:
                status = "completed"
                aggregated = ResultAggregator.aggregate(task_results)
                
            self._finish_run(execution_id, status, aggregated, execution_sessions)
            
            EBEventBus.publish_execution_completed(execution_id, status, aggregated)
            
            # Update Context
            ctx = ContextStore.instance().get(context_id)
            if ctx:
                ctx.status = ContextStatus.COMPLETED if status == "completed" else ContextStatus.FAILED
                ctx.add_history(f"execution_{status}", "system", f"Execution finished with status: {status}")

        except Exception as e:
            logger.exception(f"Execution {execution_id} encountered critical error.")
            EBEventBus.publish_execution_completed(execution_id, "failed", {})
            try:
                self._finish_run(execution_id, "failed", {"error": "The simulation stopped unexpectedly."}, execution_sessions)
            except Exception:
                logger.exception("Could not save simulation %s", execution_id)
                self._execution_results[execution_id] = {"status": "failed", "error": "The simulation result could not be saved."}

        finally:
            if execution_id in self._active_executions:
                del self._active_executions[execution_id]

    def _finish_run(
        self,
        execution_id: str,
        status: str,
        results: Dict[str, Any],
        execution_sessions: sessionmaker[Session] | None,
    ) -> None:
        ended = datetime.utcnow()
        if execution_sessions is not None:
            with execution_sessions.begin() as db:
                run = db.query(EBExecution).filter_by(execution_id=execution_id).one()
                run.status = status
                run.end_time = ended
                run.updated_at = ended
                run.aggregated_results_json = json.dumps(results)
        self._execution_results[execution_id] = {
            "status": status,
            "end_time": ended.isoformat(),
            "aggregated_results": results,
        }

    async def _execute_single_task(self, execution_id: str, task: Dict[str, Any], context_id: str) -> Dict[str, Any]:
        """
        Executes a single task via the Agent Runtime.
        """
        task_id = task["task_id"]
        agent_name = task.get("assigned_agent", "GenericAgent")
        
        EBEventBus.publish_task_started(execution_id, task_id, agent_name)
        ctx = ContextStore.instance().get(context_id)
        if ctx:
            ctx.running_tasks.append(task_id)

        result = {"status": "failed", "error": "Unknown"}
        try:
            adaptor = get_adaptor(agent_name)
            adaptor.initialize()
            
            # Extract safe context dict
            ctx_dict = {"execution_id": execution_id}
            
            # Execute
            result = adaptor.execute(task, ctx_dict)
            
            # Publish
            if result.get("status") == "completed":
                EBEventBus.publish_task_completed(execution_id, task_id, result)
            else:
                EBEventBus.publish_task_failed(execution_id, task_id, result.get("error", "Unknown error"))
                
            return result

        except Exception as e:
            logger.exception(f"Task {task_id} failed.")
            import traceback
            tb = traceback.format_exc()
            EBEventBus.publish_task_failed(execution_id, task_id, str(e))
            result = {"status": "failed", "error": str(e), "traceback": tb}
            return result
        finally:
            if ctx and task_id in ctx.running_tasks:
                ctx.running_tasks.remove(task_id)
                if result.get("status") == "completed":
                    ctx.completed_tasks.append(task_id)
                else:
                    ctx.failed_tasks.append(task_id)

    def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve execution results."""
        return self._execution_results.get(execution_id)
