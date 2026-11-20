# Dependency Graph Design

The Dependency Graph (`dependency_graph/graph.py`) is a pure Python implementation of a Directed Acyclic Graph (DAG) used to manage task execution order and constraints.

## Capabilities

1. **Topological Ordering:** Uses Kahn's algorithm to produce a valid execution sequence where all dependencies are satisfied before a task runs.
2. **Cycle Detection:** Employs a Depth-First Search (DFS) with a recursion stack to identify circular dependencies (e.g. A → B → A).
3. **Validation:** Identifies missing task IDs, self-dependencies, and cycles, returning a list of issues to the `PlannerValidator`.
4. **Serialisation:** Converts the graph structure into a JSON-serialisable format containing nodes and edges for the frontend Plan Visualiser.

## Implementation Details

- No external graph libraries (like NetworkX) are used, keeping the dependency footprint minimal.
- `DependencyNode` holds task metadata and a list of successor IDs.
- The `topological_order` method guarantees that tasks are returned in a sequence ready for execution, raising `CircularDependencyError` if the graph is not a DAG.
