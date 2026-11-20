# Agent Runtime Design (Sprint 3)

## Overview
The Agent Runtime standardises how the Executive Brain interacts with specialized AI agents. Prior to the Executive Brain, agents operated in silos. The Runtime provides a unified API and context sharing mechanism.

## Core Interface
Every agent integrates into the Executive Brain via the `BaseAgentRuntime` interface, which mandates the following methods:
- `initialize()`: Prepare resources and connect to necessary services.
- `execute(task, context)`: Process a single assigned task given the execution context.
- `capabilities()`: Return a list of supported capabilities for automatic routing.
- `metadata()`: Provide agent telemetry and operational statistics.

## Legacy Adaptors
To prevent breaking existing agents, the runtime includes a `GenericAgentAdaptor` class. This class wraps legacy agents (e.g., InventoryAgent, VisionAgent) and exposes them as `BaseAgentRuntime` compatible modules. The adaptors automatically mock safe tool execution by intercepting tool requests and routing them through the `SafeToolManager`.

## Context Flow
During `execute()`, agents receive an `ExecutionContext`. This context contains the `execution_id`, historical events, and references to shared memory, allowing the agent to maintain state consistency across parallel task executions.
