"""
Task Scheduler - Sprint 3
Interprets the dependency graph and yields ready tasks for the Execution Engine.
"""
import logging
from typing import Any, Dict, List, Set

from ..dependency_graph import DependencyGraph

logger = logging.getLogger("executive_brain.task_scheduler")


class TaskScheduler:
    """
    Manages the state of an execution run, providing tasks that are ready 
    to be executed based on dependency resolution.
    """
    
    def __init__(self, tasks: List[Dict[str, Any]]):
        self.tasks = {t["task_id"]: t for t in tasks}
        self.graph = DependencyGraph()
        self.graph.add_nodes_from_tasks(tasks)
        
        # State tracking
        self.completed_tasks: Set[str] = set()
        self.failed_tasks: Set[str] = set()
        self.running_tasks: Set[str] = set()

    def get_ready_tasks(self) -> List[Dict[str, Any]]:
        """
        Returns a list of tasks that have all dependencies met and are not 
        currently running, completed, or failed.
        """
        ready = []
        for tid, task in self.tasks.items():
            if tid in self.completed_tasks or tid in self.failed_tasks or tid in self.running_tasks:
                continue
            
            # Check dependencies
            deps = task.get("dependencies", [])
            if all(dep in self.completed_tasks for dep in deps):
                ready.append(task)
                
        # Optional: Parallel group handling could be added here if we want to restrict
        # tasks inside a parallel group to start simultaneously, but relying on deps
        # is sufficient to guarantee correctness.
        return ready

    def mark_running(self, task_id: str) -> None:
        """Mark a task as currently running."""
        if task_id in self.tasks:
            self.running_tasks.add(task_id)

    def mark_completed(self, task_id: str) -> None:
        """Mark a task as completed successfully."""
        if task_id in self.running_tasks:
            self.running_tasks.remove(task_id)
        self.completed_tasks.add(task_id)

    def mark_failed(self, task_id: str) -> None:
        """Mark a task as failed."""
        if task_id in self.running_tasks:
            self.running_tasks.remove(task_id)
        self.failed_tasks.add(task_id)
        
    def reset_task(self, task_id: str) -> None:
        """Reset a task state (e.g., for retry)."""
        self.running_tasks.discard(task_id)
        self.completed_tasks.discard(task_id)
        self.failed_tasks.discard(task_id)

    def is_plan_completed(self) -> bool:
        """True if all tasks are completed."""
        return len(self.completed_tasks) == len(self.tasks)

    def is_plan_failed(self) -> bool:
        """True if any task has failed (assuming fail-fast behavior)."""
        return len(self.failed_tasks) > 0

    def get_progress(self) -> float:
        """Returns completion percentage (0.0 to 1.0)."""
        if not self.tasks:
            return 1.0
        return len(self.completed_tasks) / len(self.tasks)
