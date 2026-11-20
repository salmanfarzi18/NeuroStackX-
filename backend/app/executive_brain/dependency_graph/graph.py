"""
Task Dependency Graph – Sprint 2
Pure Python DAG engine. No external graph library required.
Supports: topological ordering, circular dependency detection, validation.
"""
from __future__ import annotations
import logging
from collections import deque
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("executive_brain.dependency_graph")


class CircularDependencyError(Exception):
    """Raised when a circular dependency is detected in the task graph."""
    pass


class MissingTaskError(Exception):
    """Raised when a dependency references a task_id that does not exist."""
    pass


class DependencyNode:
    """Represents a single task node in the DAG."""

    def __init__(
        self,
        task_id: str,
        title: str,
        execution_mode: str,
        dependencies: List[str],
        parallel_group: Optional[str] = None,
        condition: Optional[str] = None,
        order_index: int = 0,
    ) -> None:
        self.task_id = task_id
        self.title = title
        self.execution_mode = execution_mode
        self.dependencies = dependencies          # list of task_ids this node depends on
        self.parallel_group = parallel_group
        self.condition = condition
        self.order_index = order_index
        self.successors: List[str] = []           # populated by DependencyGraph


class DependencyGraph:
    """
    Directed Acyclic Graph of task dependencies.

    Usage:
        graph = DependencyGraph()
        graph.add_nodes_from_tasks(tasks)  # tasks: list of dicts with task_id, dependencies, ...
        ordered = graph.topological_order()
        issues = graph.validate()
    """

    def __init__(self) -> None:
        self._nodes: Dict[str, DependencyNode] = {}

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def add_node(self, node: DependencyNode) -> None:
        self._nodes[node.task_id] = node

    def add_nodes_from_tasks(self, tasks: List[Dict[str, Any]]) -> None:
        """
        Build graph from a list of task dicts.
        Each dict must have: task_id, title, execution_mode, dependencies (list of task_ids)
        """
        # First pass: create nodes
        for t in tasks:
            node = DependencyNode(
                task_id=t["task_id"],
                title=t["title"],
                execution_mode=t.get("execution_mode", "sequential"),
                dependencies=t.get("dependencies", []),
                parallel_group=t.get("parallel_group"),
                condition=t.get("condition"),
                order_index=t.get("order_index", 0),
            )
            self._nodes[node.task_id] = node

        # Second pass: wire successors
        for node in self._nodes.values():
            for dep_id in node.dependencies:
                if dep_id in self._nodes:
                    self._nodes[dep_id].successors.append(node.task_id)

    def clear(self) -> None:
        self._nodes.clear()

    # ------------------------------------------------------------------
    # Algorithms
    # ------------------------------------------------------------------

    def topological_order(self) -> List[str]:
        """
        Kahn's algorithm for topological ordering.
        Returns ordered list of task_ids.
        Raises CircularDependencyError if a cycle is detected.
        """
        in_degree: Dict[str, int] = {nid: 0 for nid in self._nodes}
        for node in self._nodes.values():
            for dep_id in node.dependencies:
                if dep_id in in_degree:
                    in_degree[node.task_id] += 1

        queue: deque = deque(
            sorted(
                [nid for nid, deg in in_degree.items() if deg == 0],
                key=lambda nid: self._nodes[nid].order_index,
            )
        )
        result: List[str] = []

        while queue:
            nid = queue.popleft()
            result.append(nid)
            for succ_id in sorted(
                self._nodes[nid].successors,
                key=lambda sid: self._nodes[sid].order_index,
            ):
                in_degree[succ_id] -= 1
                if in_degree[succ_id] == 0:
                    queue.append(succ_id)

        if len(result) != len(self._nodes):
            cycle_nodes = [nid for nid, deg in in_degree.items() if deg > 0]
            raise CircularDependencyError(
                f"Circular dependency detected among tasks: {cycle_nodes}"
            )

        return result

    def detect_cycles(self) -> List[List[str]]:
        """
        DFS-based cycle detection.
        Returns list of cycles (each cycle is a list of task_ids).
        """
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        cycles: List[List[str]] = []
        path: List[str] = []

        def dfs(node_id: str) -> bool:
            visited.add(node_id)
            rec_stack.add(node_id)
            path.append(node_id)

            node = self._nodes[node_id]
            for succ_id in node.successors:
                if succ_id not in self._nodes:
                    continue
                if succ_id not in visited:
                    if dfs(succ_id):
                        return True
                elif succ_id in rec_stack:
                    # Found cycle – record it
                    cycle_start = path.index(succ_id)
                    cycles.append(path[cycle_start:] + [succ_id])

            path.pop()
            rec_stack.discard(node_id)
            return False

        for nid in self._nodes:
            if nid not in visited:
                dfs(nid)

        return cycles

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self) -> List[str]:
        """
        Validate graph integrity.
        Returns list of issue strings (empty = valid).
        """
        issues: List[str] = []

        # Check for missing dependency references
        all_ids = set(self._nodes.keys())
        for node in self._nodes.values():
            for dep_id in node.dependencies:
                if dep_id not in all_ids:
                    issues.append(
                        f"Task '{node.title}' ({node.task_id}) depends on "
                        f"unknown task_id '{dep_id}'."
                    )

        # Check for self-dependencies
        for node in self._nodes.values():
            if node.task_id in node.dependencies:
                issues.append(
                    f"Task '{node.title}' ({node.task_id}) has a self-dependency."
                )

        # Check for cycles
        try:
            self.topological_order()
        except CircularDependencyError as e:
            issues.append(str(e))

        return issues

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_json(self) -> Dict[str, Any]:
        """
        Serialise graph to JSON-compatible dict for API and visualiser.

        Returns:
            {
                "nodes": [{id, title, mode, parallel_group, condition, order}],
                "edges": [{from, to, type}]
            }
        """
        nodes = []
        edges = []
        edge_set: Set[Tuple[str, str]] = set()

        for node in self._nodes.values():
            nodes.append({
                "id": node.task_id,
                "title": node.title,
                "execution_mode": node.execution_mode,
                "parallel_group": node.parallel_group,
                "condition": node.condition,
                "order_index": node.order_index,
            })
            for dep_id in node.dependencies:
                key = (dep_id, node.task_id)
                if key not in edge_set:
                    edge_set.add(key)
                    edge_type = node.execution_mode
                    edges.append({"from": dep_id, "to": node.task_id, "type": edge_type})

        return {"nodes": nodes, "edges": edges}

    def summary(self) -> Dict[str, Any]:
        """High-level statistics about the graph."""
        try:
            order = self.topological_order()
            has_cycle = False
        except CircularDependencyError:
            order = []
            has_cycle = True

        par_groups = {
            n.parallel_group
            for n in self._nodes.values()
            if n.parallel_group
        }
        return {
            "total_nodes": len(self._nodes),
            "total_edges": sum(len(n.dependencies) for n in self._nodes.values()),
            "has_cycle": has_cycle,
            "parallel_groups": sorted(par_groups),
            "topological_order": order,
        }
