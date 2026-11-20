"""
Task Queue Service – Sprint 2
DB-backed persistent task queue using SQLAlchemy.
"""
from __future__ import annotations
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger("executive_brain.task_queue")


class TaskQueueService:
    """
    Manages the EB task queue.

    Uses SQLAlchemy session passed per call (no singleton session stored).
    Falls back to in-memory operation when no DB session is provided.
    """

    def __init__(self) -> None:
        # In-memory fallback store {task_id: dict}
        self._memory_store: Dict[str, Dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # Enqueue
    # ------------------------------------------------------------------

    def enqueue(
        self,
        task_dict: Dict[str, Any],
        db=None,
    ) -> str:
        """
        Add a task to the queue.

        Args:
            task_dict: Dict from PlanTask2.to_dict()
            db:        SQLAlchemy session (optional; falls back to memory)

        Returns:
            task_id
        """
        tid = task_dict["task_id"]

        if db:
            try:
                from app.models.eb_models import EBTask
                row = EBTask(
                    task_id=tid,
                    plan_id=task_dict["plan_id"],
                    goal_id=task_dict["goal_id"],
                    title=task_dict["title"],
                    description=task_dict.get("description", ""),
                    priority=task_dict.get("priority", "medium"),
                    execution_mode=task_dict.get("execution_mode", "sequential"),
                    order_index=task_dict.get("order_index", 0),
                    dependencies_json=json.dumps(task_dict.get("dependencies", [])),
                    assigned_agent=task_dict.get("assigned_agent"),
                    assigned_tool=task_dict.get("assigned_tool"),
                    required_agent_capability=task_dict.get("required_agent_capability"),
                    required_tool_capability=task_dict.get("required_tool_capability"),
                    estimated_duration_seconds=task_dict.get("estimated_duration_seconds", 60),
                    status="queued",
                    retry_count=0,
                    condition=task_dict.get("condition"),
                    tags=json.dumps(task_dict.get("tags", [])),
                )
                db.add(row)
                db.commit()
                db.refresh(row)
                logger.info("Task enqueued (DB) | task_id=%s", tid)
            except Exception as exc:
                db.rollback()
                logger.warning("DB enqueue failed, using memory: %s", exc)
                self._memory_store[tid] = task_dict
        else:
            self._memory_store[tid] = task_dict
            logger.info("Task enqueued (memory) | task_id=%s", tid)

        return tid

    def enqueue_plan_tasks(self, tasks: List[Dict[str, Any]], db=None) -> List[str]:
        """Enqueue all tasks from a plan. Returns list of task_ids."""
        return [self.enqueue(t, db=db) for t in tasks]

    # ------------------------------------------------------------------
    # Retrieve
    # ------------------------------------------------------------------

    def get_by_task_id(self, task_id: str, db=None) -> Optional[Dict[str, Any]]:
        """Get a single task by ID."""
        if db:
            try:
                from app.models.eb_models import EBTask
                row = db.query(EBTask).filter(EBTask.task_id == task_id).first()
                if row:
                    return self._row_to_dict(row)
            except Exception:
                pass
        return self._memory_store.get(task_id)

    def get_by_goal(self, goal_id: str, db=None) -> List[Dict[str, Any]]:
        """Return all tasks for a goal_id, ordered by order_index."""
        if db:
            try:
                from app.models.eb_models import EBTask
                rows = (
                    db.query(EBTask)
                    .filter(EBTask.goal_id == goal_id)
                    .order_by(EBTask.order_index)
                    .all()
                )
                return [self._row_to_dict(r) for r in rows]
            except Exception:
                pass
        return sorted(
            [t for t in self._memory_store.values() if t.get("goal_id") == goal_id],
            key=lambda x: x.get("order_index", 0),
        )

    def get_by_plan(self, plan_id: str, db=None) -> List[Dict[str, Any]]:
        """Return all tasks for a plan_id."""
        if db:
            try:
                from app.models.eb_models import EBTask
                rows = (
                    db.query(EBTask)
                    .filter(EBTask.plan_id == plan_id)
                    .order_by(EBTask.order_index)
                    .all()
                )
                return [self._row_to_dict(r) for r in rows]
            except Exception:
                pass
        return sorted(
            [t for t in self._memory_store.values() if t.get("plan_id") == plan_id],
            key=lambda x: x.get("order_index", 0),
        )

    def list_all(self, db=None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all tasks, optionally filtered by status."""
        if db:
            try:
                from app.models.eb_models import EBTask
                q = db.query(EBTask)
                if status_filter:
                    q = q.filter(EBTask.status == status_filter)
                return [self._row_to_dict(r) for r in q.order_by(EBTask.order_index).all()]
            except Exception:
                pass
        tasks = list(self._memory_store.values())
        if status_filter:
            tasks = [t for t in tasks if t.get("status") == status_filter]
        return sorted(tasks, key=lambda x: x.get("order_index", 0))

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update_status(
        self,
        task_id: str,
        status: str,
        db=None,
        assigned_agent: Optional[str] = None,
        assigned_tool: Optional[str] = None,
    ) -> bool:
        """Update task status (and optionally agent/tool assignment)."""
        if db:
            try:
                from app.models.eb_models import EBTask
                row = db.query(EBTask).filter(EBTask.task_id == task_id).first()
                if row:
                    row.status = status
                    row.updated_at = datetime.utcnow()
                    if assigned_agent:
                        row.assigned_agent = assigned_agent
                    if assigned_tool:
                        row.assigned_tool = assigned_tool
                    db.commit()
                    return True
            except Exception:
                pass

        if task_id in self._memory_store:
            self._memory_store[task_id]["status"] = status
            if assigned_agent:
                self._memory_store[task_id]["assigned_agent"] = assigned_agent
            if assigned_tool:
                self._memory_store[task_id]["assigned_tool"] = assigned_tool
            return True
        return False

    def increment_retry(self, task_id: str, db=None) -> int:
        """Increment retry count and return new count."""
        if db:
            try:
                from app.models.eb_models import EBTask
                row = db.query(EBTask).filter(EBTask.task_id == task_id).first()
                if row:
                    row.retry_count += 1
                    row.updated_at = datetime.utcnow()
                    db.commit()
                    return row.retry_count
            except Exception:
                pass
        if task_id in self._memory_store:
            count = self._memory_store[task_id].get("retry_count", 0) + 1
            self._memory_store[task_id]["retry_count"] = count
            return count
        return 0

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def queue_stats(self, db=None) -> Dict[str, int]:
        """Return counts by status."""
        tasks = self.list_all(db=db)
        stats: Dict[str, int] = {}
        for t in tasks:
            s = t.get("status", "unknown")
            stats[s] = stats.get(s, 0) + 1
        return stats

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_dict(row) -> Dict[str, Any]:
        return {
            "task_id": row.task_id,
            "plan_id": row.plan_id,
            "goal_id": row.goal_id,
            "title": row.title,
            "description": row.description,
            "priority": row.priority,
            "execution_mode": row.execution_mode,
            "order_index": row.order_index,
            "dependencies": json.loads(row.dependencies_json or "[]"),
            "assigned_agent": row.assigned_agent,
            "assigned_tool": row.assigned_tool,
            "required_agent_capability": row.required_agent_capability,
            "required_tool_capability": row.required_tool_capability,
            "estimated_duration_seconds": row.estimated_duration_seconds,
            "status": row.status,
            "retry_count": row.retry_count,
            "condition": row.condition,
            "tags": json.loads(row.tags or "[]"),
        }
