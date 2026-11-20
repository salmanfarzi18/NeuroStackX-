"""
Executive Brain – Validation Tests
Sprint 1: Unit tests for all 10 components.
Run with: python -m pytest executive_brain_tests/ -v
"""
import sys
import os
import unittest
from datetime import datetime

# Ensure backend/app is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from app.executive_brain.schemas import (
    GoalInput, GoalClassified, GoalCategory, GoalPriority, GoalStatus,
    ValidationResult, ExecutionPlan, PlanTask, TaskDependency,
    TaskStatus, TaskPriority, EffortLevel, PlanStatus,
    ContextStatus, ExecutionContext, AgentAssignment, ToolUsageRecord,
    IntermediateResult, HistoryEntry,
    ReflectionOutcome, RetryStrategy, ReflectionRecord, ReflectionSummary,
    PolicyAction, PolicyDecisionOutcome, PolicyDefinition, PolicyDecision,
)
from app.executive_brain.goal_engine import GoalEngine, GoalClassifier
from app.executive_brain.planner import Planner
from app.executive_brain.task_decomposer import TaskDecomposer
from app.executive_brain.agent_registry import AgentRegistry, AgentDescriptor
from app.executive_brain.tool_registry import ToolRegistry, ToolDescriptor
from app.executive_brain.execution_context import ContextFactory, ContextStore
from app.executive_brain.memory_manager import MemoryManager
from app.executive_brain.reflection import ReflectionInterface
from app.executive_brain.confidence_engine import ConfidenceEngine, ConfidenceScore, RiskLevel
from app.executive_brain.policy_engine import PolicyEngine


# ===========================================================================
# TEST 1: Goal Engine
# ===========================================================================

class TestGoalEngine(unittest.TestCase):
    """Validate goal parsing, classification, prioritization, and rejection."""

    def setUp(self):
        self.engine = GoalEngine()

    def _make_input(self, text, **kwargs):
        return GoalInput(goal_text=text, **kwargs)

    # -- Classification --

    def test_classify_inventory_goal(self):
        inp = self._make_input("Analyse current stock levels and identify reorder points.")
        result = self.engine.submit(inp)
        self.assertEqual(result.status, GoalStatus.CLASSIFIED.value)
        self.assertEqual(result.category, GoalCategory.INVENTORY.value)
        self.assertGreater(result.confidence, 0.0)

    def test_classify_vision_goal(self):
        inp = self._make_input("Run YOLO detection on the warehouse camera feed to detect items.")
        result = self.engine.submit(inp)
        self.assertEqual(result.category, GoalCategory.VISION.value)

    def test_classify_prediction_goal(self):
        inp = self._make_input("Forecast demand for the next 30 days using ML models.")
        result = self.engine.submit(inp)
        self.assertEqual(result.category, GoalCategory.PREDICTION.value)

    def test_classify_iot_goal(self):
        inp = self._make_input("Monitor IoT sensor temperature and trigger alerts on threshold breaches.")
        result = self.engine.submit(inp)
        self.assertEqual(result.category, GoalCategory.IOT.value)

    def test_classify_bi_goal(self):
        inp = self._make_input("Generate a BI dashboard with KPI metrics and revenue insights.")
        result = self.engine.submit(inp)
        self.assertEqual(result.category, GoalCategory.BUSINESS_INTELLIGENCE.value)

    def test_classify_risk_goal(self):
        inp = self._make_input("Identify high-risk expired products and evaluate stock shortage.")
        result = self.engine.submit(inp)
        self.assertIn(result.category, [GoalCategory.RISK.value, GoalCategory.MULTI_DOMAIN.value])

    def test_classify_unknown_goal(self):
        inp = self._make_input("Please bake a chocolate cake and decorate it nicely.")
        result = self.engine.submit(inp)
        self.assertIn(result.category, [GoalCategory.UNKNOWN.value, GoalCategory.MULTI_DOMAIN.value])


    # -- Priority --

    def test_priority_critical(self):
        inp = self._make_input("URGENT: critical stock outage emergency requires immediate action.")
        result = self.engine.submit(inp)
        self.assertEqual(result.priority, GoalPriority.CRITICAL.value)

    def test_priority_high(self):
        inp = self._make_input("This is an important inventory check, please escalate soon.")
        result = self.engine.submit(inp)
        self.assertEqual(result.priority, GoalPriority.HIGH.value)

    def test_priority_default_medium(self):
        inp = self._make_input("Analyse stock levels and reorder points for all SKUs.")
        result = self.engine.submit(inp)
        self.assertEqual(result.priority, GoalPriority.MEDIUM.value)

    def test_priority_hint_override(self):
        inp = self._make_input(
            "Generate BI report for the quarter.",
            priority_hint=GoalPriority.LOW
        )
        result = self.engine.submit(inp)
        self.assertEqual(result.priority, GoalPriority.LOW.value)

    def test_category_hint_override(self):
        inp = self._make_input(
            "This goal should be forced into procurement category.",
            category_hint=GoalCategory.PROCUREMENT
        )
        result = self.engine.submit(inp)
        self.assertEqual(result.category, GoalCategory.PROCUREMENT.value)
        self.assertEqual(result.confidence, 1.0)

    # -- Validation --

    def test_validation_passes(self):
        inp = self._make_input("Analyse inventory stock levels and generate reorder plan.")
        result = self.engine.submit(inp)
        self.assertTrue(result.validation.is_valid)

    def test_blocked_content_rejected(self):
        inp = self._make_input("delete all records in the database immediately.")
        result = self.engine.submit(inp)
        self.assertFalse(result.validation.is_valid)
        self.assertEqual(result.status, GoalStatus.REJECTED.value)

    def test_goal_id_is_uuid(self):
        inp = self._make_input("Generate an inventory report for all SKUs.")
        result = self.engine.submit(inp)
        import uuid
        self.assertIsNotNone(uuid.UUID(result.goal_id))

    def test_pydantic_rejects_short_text(self):
        with self.assertRaises(Exception):
            GoalInput(goal_text="Short")

    def test_metadata_passthrough(self):
        inp = self._make_input(
            "Analyse demand forecast for Q4.",
            metadata={"source": "dashboard", "user_id": 42}
        )
        result = self.engine.submit(inp)
        self.assertEqual(result.metadata["source"], "dashboard")


# ===========================================================================
# TEST 2: Classifier (unit)
# ===========================================================================

class TestGoalClassifier(unittest.TestCase):

    def test_classifier_returns_tuple(self):
        cat, conf = GoalClassifier.classify_category("stock reorder inventory shelf")
        self.assertIsInstance(cat, str)
        self.assertIsInstance(conf, float)

    def test_confidence_range(self):
        _, conf = GoalClassifier.classify_category("vision camera yolo detect bounding box")
        self.assertGreaterEqual(conf, 0.0)
        self.assertLessEqual(conf, 1.0)

    def test_multi_domain_when_tied(self):
        cat, _ = GoalClassifier.classify_category(
            "stock inventory reorder predict forecast demand ml model"
        )
        self.assertIn(cat, [GoalCategory.INVENTORY.value, GoalCategory.MULTI_DOMAIN.value,
                             GoalCategory.PREDICTION.value])

    def test_unknown_with_no_signals(self):
        cat, conf = GoalClassifier.classify_category("hello world test ping")
        self.assertEqual(cat, GoalCategory.UNKNOWN.value)
        self.assertEqual(conf, 0.0)


# ===========================================================================
# TEST 3: Planner
# ===========================================================================

class TestPlanner(unittest.TestCase):
    """Validate planner creates execution plans with correct structure."""

    def setUp(self):
        self.planner = Planner()
        self.engine = GoalEngine()

    def _classified_goal(self, text, **kwargs):
        return self.engine.submit(GoalInput(goal_text=text, **kwargs))

    def test_plan_created(self):
        goal = self._classified_goal("Analyse stock levels and generate reorder recommendations.")
        plan = self.planner.create_plan(goal)
        self.assertIsInstance(plan, ExecutionPlan)
        self.assertEqual(plan.goal_id, goal.goal_id)

    def test_plan_has_tasks(self):
        goal = self._classified_goal("Run YOLO detection on warehouse camera image feed.")
        plan = self.planner.create_plan(goal)
        self.assertGreater(len(plan.tasks), 0)

    def test_plan_tasks_ordered(self):
        goal = self._classified_goal("Forecast demand using ML prediction models.")
        plan = self.planner.create_plan(goal)
        for i, task in enumerate(plan.tasks):
            self.assertEqual(task.order_index, i)

    def test_task_dependencies_wired(self):
        goal = self._classified_goal("Analyse inventory stock levels and produce a reorder plan.")
        plan = self.planner.create_plan(goal)
        # All tasks except the first should have at least one dependency
        for task in plan.tasks[1:]:
            self.assertGreater(
                len(task.dependencies), 0,
                f"Task '{task.title}' has no dependencies."
            )

    def test_first_task_has_no_dependencies(self):
        goal = self._classified_goal("Monitor IoT sensor temperature and trigger alerts.")
        plan = self.planner.create_plan(goal)
        self.assertEqual(len(plan.tasks[0].dependencies), 0)

    def test_plan_status_ready(self):
        goal = self._classified_goal("Generate BI KPI dashboard with revenue metrics.")
        plan = self.planner.create_plan(goal)
        self.assertEqual(plan.status, PlanStatus.READY.value)

    def test_estimated_total_seconds_positive(self):
        goal = self._classified_goal("Procure stock from suppliers for next quarter.")
        plan = self.planner.create_plan(goal)
        self.assertGreater(plan.estimated_total_seconds, 0)

    def test_unknown_goal_gets_plan(self):
        goal = self._classified_goal("Something completely unrelated to any warehouse domain here.")
        plan = self.planner.create_plan(goal)
        self.assertIsNotNone(plan)
        self.assertGreater(len(plan.tasks), 0)

    def test_plan_title_includes_goal_text(self):
        text = "Analyse cost drivers and budget adherence for all departments."
        goal = self._classified_goal(text)
        plan = self.planner.create_plan(goal)
        self.assertIn("Plan:", plan.title)

    def test_critical_goal_maps_to_critical_tasks(self):
        goal = self._classified_goal(
            "URGENT critical stock outage emergency requires immediate inventory action.",
        )
        plan = self.planner.create_plan(goal)
        self.assertTrue(
            any(t.priority == TaskPriority.CRITICAL.value for t in plan.tasks)
        )


# ===========================================================================
# TEST 4: Task Decomposer
# ===========================================================================

class TestTaskDecomposer(unittest.TestCase):
    """Validate task decomposition into sub-tasks."""

    def setUp(self):
        self.decomposer = TaskDecomposer()
        self.planner = Planner()
        self.engine = GoalEngine()

    def _get_plan(self, text):
        goal = self.engine.submit(GoalInput(goal_text=text))
        return self.planner.create_plan(goal)

    def test_large_task_decomposes(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Heavy computation task",
            description="A very large computation",
            estimated_effort=EffortLevel.LARGE,
            estimated_effort_seconds=300,
        )
        result = self.decomposer.decompose(task)
        self.assertGreater(len(result), 1)

    def test_small_task_passes_through(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Quick lookup",
            description="A trivial lookup",
            estimated_effort=EffortLevel.SMALL,
            estimated_effort_seconds=10,
        )
        result = self.decomposer.decompose(task)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].task_id, task.task_id)

    def test_medium_task_passes_through(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Medium analysis",
            description="A medium effort task",
            estimated_effort=EffortLevel.MEDIUM,
            estimated_effort_seconds=60,
        )
        result = self.decomposer.decompose(task)
        self.assertEqual(len(result), 1)

    def test_extra_large_task_decomposes_to_5(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Massive data processing",
            description="Huge computation",
            estimated_effort=EffortLevel.EXTRA_LARGE,
            estimated_effort_seconds=900,
        )
        result = self.decomposer.decompose(task)
        self.assertEqual(len(result), 5)

    def test_sub_tasks_inherit_capabilities(self):
        task = PlanTask(
            plan_id="test-plan",
            title="ML training",
            description="Train model",
            estimated_effort=EffortLevel.LARGE,
            estimated_effort_seconds=300,
            required_agent_capability="prediction",
            required_tool_capability="database",
        )
        result = self.decomposer.decompose(task)
        for sub in result:
            self.assertEqual(sub.required_agent_capability, "prediction")
            self.assertEqual(sub.required_tool_capability, "database")

    def test_sub_tasks_sequential_deps(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Complex analysis",
            description="Big task",
            estimated_effort=EffortLevel.LARGE,
            estimated_effort_seconds=300,
        )
        result = self.decomposer.decompose(task)
        for i, sub in enumerate(result[1:], 1):
            self.assertGreater(len(sub.dependencies), 0)

    def test_decomposed_tags_include_decomposed(self):
        task = PlanTask(
            plan_id="test-plan",
            title="Heavy processing",
            description="Big task",
            estimated_effort=EffortLevel.LARGE,
            estimated_effort_seconds=300,
            tags=["inventory"],
        )
        result = self.decomposer.decompose(task)
        for sub in result:
            self.assertIn("decomposed", sub.tags)

    def test_decompose_plan_tasks_flat_list(self):
        plan = self._get_plan("Run demand forecast with ML model prediction pipeline.")
        result = self.decomposer.decompose_plan_tasks(plan.tasks)
        self.assertGreaterEqual(len(result), len(plan.tasks))


# ===========================================================================
# TEST 5: Agent Registry
# ===========================================================================

class TestAgentRegistry(unittest.TestCase):
    """Validate agent registration and discovery."""

    def setUp(self):
        # Fresh registry per test (reset singleton)
        AgentRegistry._instance = None
        self.registry = AgentRegistry.instance()

    def test_seeded_agents_present(self):
        agents = self.registry.list_all()
        self.assertGreater(len(agents), 0)

    def test_specific_v1_agents_registered(self):
        expected = [
            "inventory_agent", "demand_agent", "cost_agent", "risk_agent",
            "vision_agent", "predictive_intelligence", "business_intelligence",
        ]
        for agent_id in expected:
            agent = self.registry.get(agent_id)
            self.assertIsNotNone(agent, f"Agent '{agent_id}' not found in registry.")

    def test_discover_by_capability(self):
        agents = self.registry.discover("inventory")
        self.assertGreater(len(agents), 0)
        for a in agents:
            self.assertIn("inventory", {c.lower() for c in a.capabilities})

    def test_discover_vision_capability(self):
        agents = self.registry.discover("vision")
        self.assertGreater(len(agents), 0)

    def test_discover_prediction_capability(self):
        agents = self.registry.discover("prediction")
        self.assertGreater(len(agents), 0)

    def test_register_new_agent(self):
        desc = AgentDescriptor(
            agent_id="test_agent_v2",
            name="Test Agent v2",
            description="Test agent for unit testing.",
            capabilities={"test_capability", "unit_test"},
            module_path="app.agents.test",
        )
        self.registry.register(desc)
        found = self.registry.get("test_agent_v2")
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "Test Agent v2")

    def test_discover_custom_capability(self):
        desc = AgentDescriptor(
            agent_id="custom_agent",
            name="Custom Agent",
            description="Custom.",
            capabilities={"custom_skill_xyz"},
            module_path="app.agents.custom",
        )
        self.registry.register(desc)
        found = self.registry.discover("custom_skill_xyz")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].agent_id, "custom_agent")

    def test_unregister_agent(self):
        self.registry.register(AgentDescriptor(
            agent_id="temp_agent",
            name="Temp",
            description="Temporary",
            capabilities={"temp"},
            module_path="app.agents.temp",
        ))
        self.assertTrue(self.registry.unregister("temp_agent"))
        self.assertIsNone(self.registry.get("temp_agent"))

    def test_deactivate_agent(self):
        self.registry.deactivate("inventory_agent")
        agents = self.registry.discover("inventory", active_only=True)
        ids = [a.agent_id for a in agents]
        self.assertNotIn("inventory_agent", ids)

    def test_list_capabilities_not_empty(self):
        caps = self.registry.list_capabilities()
        self.assertGreater(len(caps), 0)
        self.assertIn("inventory", caps)
        self.assertIn("vision", caps)


# ===========================================================================
# TEST 6: Tool Registry
# ===========================================================================

class TestToolRegistry(unittest.TestCase):
    """Validate tool registration and capability-based discovery."""

    def setUp(self):
        ToolRegistry._instance = None
        self.registry = ToolRegistry.instance()

    def test_seeded_tools_present(self):
        tools = self.registry.list_all()
        self.assertGreater(len(tools), 0)

    def test_specific_tools_registered(self):
        expected = ["database", "yolo_vision", "ocr", "llm", "rag", "reporting",
                    "scheduler", "iot_hal", "shared_memory", "websocket"]
        for tool_id in expected:
            tool = self.registry.get(tool_id)
            self.assertIsNotNone(tool, f"Tool '{tool_id}' not found in registry.")

    def test_find_database_by_capability(self):
        tools = self.registry.find_by_capability("database")
        self.assertGreater(len(tools), 0)

    def test_find_vision_tool(self):
        tools = self.registry.find_by_capability("vision")
        self.assertGreater(len(tools), 0)

    def test_find_ocr_tool(self):
        tools = self.registry.find_by_capability("ocr")
        ids = [t.tool_id for t in tools]
        self.assertIn("ocr", ids)

    def test_register_new_tool(self):
        desc = ToolDescriptor(
            tool_id="new_tool_xyz",
            name="New Tool",
            description="Test tool.",
            capabilities={"new_cap", "test"},
            tool_type="internal",
        )
        self.registry.register(desc)
        found = self.registry.get("new_tool_xyz")
        self.assertIsNotNone(found)

    def test_set_availability(self):
        self.registry.set_availability("mcp_future", True)
        tool = self.registry.get("mcp_future")
        self.assertTrue(tool.is_available)

    def test_unregister_tool(self):
        self.registry.register(ToolDescriptor(
            tool_id="temp_tool",
            name="Temp Tool",
            description="Temp.",
            capabilities={"temp_cap"},
            tool_type="internal",
        ))
        self.assertTrue(self.registry.unregister("temp_tool"))
        self.assertIsNone(self.registry.get("temp_tool"))

    def test_list_capabilities(self):
        caps = self.registry.list_capabilities()
        self.assertIn("database", caps)
        self.assertIn("ocr", caps)
        self.assertIn("llm", caps)


# ===========================================================================
# TEST 7: Execution Context
# ===========================================================================

class TestExecutionContext(unittest.TestCase):
    """Validate execution context creation and management."""

    def setUp(self):
        ContextStore._instance = None
        AgentRegistry._instance = None
        self.engine = GoalEngine()
        self.planner = Planner()
        self.store = ContextStore.instance()

    def _make_context(self, text="Analyse inventory stock levels and reorder points."):
        goal = self.engine.submit(GoalInput(goal_text=text))
        plan = self.planner.create_plan(goal)
        return ContextFactory.create(goal, plan)

    def test_context_created(self):
        ctx = self._make_context()
        self.assertIsInstance(ctx, ExecutionContext)

    def test_context_has_goal(self):
        ctx = self._make_context()
        self.assertIsNotNone(ctx.goal)

    def test_context_has_plan(self):
        ctx = self._make_context()
        self.assertIsNotNone(ctx.plan)

    def test_context_has_tasks(self):
        ctx = self._make_context()
        self.assertGreater(len(ctx.tasks), 0)

    def test_context_status_planning(self):
        ctx = self._make_context()
        self.assertEqual(ctx.status, ContextStatus.PLANNING.value)

    def test_context_has_history(self):
        ctx = self._make_context()
        self.assertGreater(len(ctx.history), 0)

    def test_context_history_has_created_event(self):
        ctx = self._make_context()
        event_types = [h.event_type for h in ctx.history]
        self.assertIn("context_created", event_types)

    def test_add_history_entry(self):
        ctx = self._make_context()
        initial_count = len(ctx.history)
        ctx.add_history("test_event", "test_actor", "Test message")
        self.assertEqual(len(ctx.history), initial_count + 1)

    def test_context_store_save_and_retrieve(self):
        ctx = self._make_context()
        self.store.save(ctx)
        retrieved = self.store.get(ctx.context_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.context_id, ctx.context_id)

    def test_context_store_update_status(self):
        ctx = self._make_context()
        self.store.save(ctx)
        self.store.update_status(ctx.context_id, ContextStatus.EXECUTING)
        updated = self.store.get(ctx.context_id)
        self.assertEqual(updated.status, ContextStatus.EXECUTING.value)

    def test_context_without_plan(self):
        goal = self.engine.submit(GoalInput(goal_text="Analyse stock inventory reorder safety."))
        ctx = ContextFactory.create(goal)
        self.assertIsNone(ctx.plan)
        self.assertEqual(ctx.status, ContextStatus.CREATED.value)

    def test_context_id_is_uuid(self):
        import uuid
        ctx = self._make_context()
        self.assertIsNotNone(uuid.UUID(ctx.context_id))


# ===========================================================================
# TEST 8: Memory Manager
# ===========================================================================

class TestMemoryManager(unittest.TestCase):
    """Validate working and long-term memory read/write."""

    def setUp(self):
        MemoryManager._instance = None
        self.mm = MemoryManager.instance()

    def test_write_and_read_working(self):
        self.mm.write_working("test_key", "hello_value")
        result = self.mm.read_working("test_key")
        self.assertEqual(result, "hello_value")

    def test_read_missing_key_returns_none(self):
        result = self.mm.read_working("nonexistent_key_xyz")
        self.assertIsNone(result)

    def test_write_and_read_long_term(self):
        self.mm.write_long_term("lt_key", {"score": 0.95})
        result = self.mm.read_long_term("lt_key")
        self.assertEqual(result["score"], 0.95)

    def test_delete_working(self):
        self.mm.write_working("del_key", "value")
        self.assertTrue(self.mm.delete_working("del_key"))
        self.assertIsNone(self.mm.read_working("del_key"))

    def test_delete_long_term(self):
        self.mm.write_long_term("del_lt_key", "lt_value")
        self.assertTrue(self.mm.delete_long_term("del_lt_key"))
        self.assertIsNone(self.mm.read_long_term("del_lt_key"))

    def test_working_memory_ttl_expires(self):
        import time
        self.mm.write_working("expiry_key", "expiry_val", ttl_seconds=0.05)
        time.sleep(0.1)
        result = self.mm.read_working("expiry_key")
        self.assertIsNone(result)

    def test_no_ttl_does_not_expire(self):
        self.mm.write_working("persistent_key", "persistent_val", ttl_seconds=None)
        import time
        time.sleep(0.05)
        result = self.mm.read_working("persistent_key")
        self.assertEqual(result, "persistent_val")

    def test_list_working_keys(self):
        self.mm.write_working("list_key_1", "val1")
        self.mm.write_working("list_key_2", "val2")
        keys = self.mm.list_working_keys()
        self.assertIn("list_key_1", keys)
        self.assertIn("list_key_2", keys)

    def test_stats(self):
        stats = self.mm.stats()
        self.assertIn("working_memory_keys", stats)
        self.assertIn("long_term_memory_keys", stats)

    def test_working_memory_overwrite(self):
        self.mm.write_working("overwrite_key", "first")
        self.mm.write_working("overwrite_key", "second")
        self.assertEqual(self.mm.read_working("overwrite_key"), "second")


# ===========================================================================
# TEST 9: Reflection Interface
# ===========================================================================

class TestReflectionInterface(unittest.TestCase):
    """Validate reflection recording and summarisation."""

    def setUp(self):
        ReflectionInterface._instance = None
        self.ri = ReflectionInterface.instance()
        self.context_id = "test-context-001"
        self.task_id_1 = "task-001"
        self.task_id_2 = "task-002"

    def test_record_success(self):
        record = self.ri.record(
            context_id=self.context_id,
            task_id=self.task_id_1,
            outcome=ReflectionOutcome.SUCCESS,
            confidence=0.95,
            observations=["Completed in 2.1 seconds."],
        )
        self.assertEqual(record.outcome, ReflectionOutcome.SUCCESS.value)
        self.assertEqual(record.confidence, 0.95)

    def test_record_failure(self):
        record = self.ri.record(
            context_id=self.context_id,
            task_id=self.task_id_2,
            outcome=ReflectionOutcome.FAILURE,
            confidence=0.0,
            error_message="Database connection timed out.",
            retry_suggestion=RetryStrategy.BACKOFF,
        )
        self.assertEqual(record.outcome, ReflectionOutcome.FAILURE.value)
        self.assertEqual(record.error_message, "Database connection timed out.")

    def test_confidence_clamped_upper(self):
        record = self.ri.record(
            context_id=self.context_id,
            task_id="task-003",
            outcome=ReflectionOutcome.SUCCESS,
            confidence=1.5,  # Over 1.0
        )
        self.assertLessEqual(record.confidence, 1.0)

    def test_confidence_clamped_lower(self):
        record = self.ri.record(
            context_id=self.context_id,
            task_id="task-004",
            outcome=ReflectionOutcome.FAILURE,
            confidence=-0.5,
        )
        self.assertGreaterEqual(record.confidence, 0.0)

    def test_get_records(self):
        ctx = "summarise-test-ctx"
        self.ri.record(ctx, "t1", ReflectionOutcome.SUCCESS, 0.9)
        self.ri.record(ctx, "t2", ReflectionOutcome.FAILURE, 0.2)
        records = self.ri.get_records(ctx)
        self.assertEqual(len(records), 2)

    def test_filter_by_outcome(self):
        ctx = "filter-test-ctx"
        self.ri.record(ctx, "t1", ReflectionOutcome.SUCCESS, 0.9)
        self.ri.record(ctx, "t2", ReflectionOutcome.FAILURE, 0.1)
        successes = self.ri.get_records(ctx, outcome_filter=ReflectionOutcome.SUCCESS)
        self.assertEqual(len(successes), 1)
        self.assertEqual(successes[0].outcome, ReflectionOutcome.SUCCESS.value)

    def test_summarise_all_success(self):
        ctx = "summary-success-ctx"
        for i in range(3):
            self.ri.record(ctx, f"t{i}", ReflectionOutcome.SUCCESS, 0.9)
        summary = self.ri.summarise(ctx)
        self.assertEqual(summary.succeeded, 3)
        self.assertEqual(summary.overall_outcome, ReflectionOutcome.SUCCESS.value)

    def test_summarise_with_failure(self):
        ctx = "summary-fail-ctx"
        self.ri.record(ctx, "t1", ReflectionOutcome.SUCCESS, 0.9)
        self.ri.record(ctx, "t2", ReflectionOutcome.FAILURE, 0.1)
        summary = self.ri.summarise(ctx)
        self.assertEqual(summary.overall_outcome, ReflectionOutcome.FAILURE.value)

    def test_summarise_empty_context(self):
        summary = self.ri.summarise("empty-context-xyz")
        self.assertEqual(summary.total_tasks, 0)
        self.assertEqual(summary.average_confidence, 0.0)

    def test_clear(self):
        ctx = "clear-test-ctx"
        self.ri.record(ctx, "t1", ReflectionOutcome.SUCCESS, 0.9)
        self.ri.clear(ctx)
        records = self.ri.get_records(ctx)
        self.assertEqual(len(records), 0)


# ===========================================================================
# TEST 10: Confidence Engine
# ===========================================================================

class TestConfidenceEngine(unittest.TestCase):
    """Validate confidence scoring interface."""

    def setUp(self):
        self.engine = ConfidenceEngine()

    def test_score_zero_data_points(self):
        score = self.engine.score_from_data(0)
        self.assertEqual(score.value, 0.0)
        self.assertEqual(score.level, RiskLevel.CRITICAL)

    def test_score_few_data_points_low(self):
        score = self.engine.score_from_data(3)
        self.assertLess(score.value, 75.0)
        self.assertIn(score.level, [RiskLevel.HIGH, RiskLevel.CRITICAL])

    def test_score_many_data_points_high(self):
        score = self.engine.score_from_data(50)
        self.assertGreaterEqual(score.value, 65.0)

    def test_score_range(self):
        for n in [0, 1, 5, 10, 20, 100]:
            score = self.engine.score_from_data(n)
            self.assertGreaterEqual(score.value, 0.0)
            self.assertLessEqual(score.value, 100.0)

    def test_variance_penalty(self):
        low_var = self.engine.score_from_data(50, variance=0.0)
        high_var = self.engine.score_from_data(50, variance=2.0)
        self.assertGreaterEqual(low_var.value, high_var.value)

    def test_normalised_property(self):
        score = self.engine.score_from_data(30)
        self.assertAlmostEqual(score.normalised, score.value / 100.0, places=4)

    def test_is_reliable(self):
        reliable = self.engine.score_from_data(50)
        self.assertTrue(reliable.is_reliable)

    def test_not_reliable(self):
        unreliable = self.engine.score_from_data(0)
        self.assertFalse(unreliable.is_reliable)

    def test_aggregate_scores(self):
        scores = [90.0, 70.0, 80.0]
        result = self.engine.score_from_context(scores)
        expected = sum(scores) / len(scores)
        self.assertAlmostEqual(result.value, expected, places=1)

    def test_aggregate_with_weights(self):
        scores = [100.0, 0.0]
        weights = [0.9, 0.1]
        result = self.engine.score_from_context(scores, weights=weights)
        self.assertGreater(result.value, 80.0)

    def test_aggregate_empty_scores(self):
        result = self.engine.score_from_context([])
        self.assertEqual(result.level, RiskLevel.CRITICAL)

    def test_returns_confidence_score(self):
        result = self.engine.score_from_data(25)
        self.assertIsInstance(result, ConfidenceScore)
        self.assertIsInstance(result.rationale, str)

    def test_risk_level_mapping(self):
        high_conf = self.engine.score_from_data(100, variance=0.0)
        self.assertEqual(high_conf.level, RiskLevel.LOW)


# ===========================================================================
# TEST 11: Policy Engine
# ===========================================================================

class TestPolicyEngine(unittest.TestCase):
    """Validate policy definitions and evaluation."""

    def setUp(self):
        PolicyEngine._instance = None
        self.engine = PolicyEngine.instance()

    def test_built_in_policies_loaded(self):
        policies = self.engine.list_policies(active_only=False)
        self.assertGreater(len(policies), 0)

    def test_specific_policies_present(self):
        expected = [
            "max_retries", "escalation_confidence_threshold",
            "auto_approve_low_risk", "execution_timeout",
        ]
        for name in expected:
            p = self.engine.get_policy(name)
            self.assertIsNotNone(p, f"Policy '{name}' not found.")

    def test_retry_allowed(self):
        decision = self.engine.evaluate("retry_task", {"retry_count": 1})
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.RETRY_ALLOWED.value)
        self.assertTrue(decision.allow_execution)

    def test_retry_exhausted(self):
        decision = self.engine.evaluate("retry_task", {"retry_count": 3})
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.RETRY_EXHAUSTED.value)
        self.assertFalse(decision.allow_execution)

    def test_auto_approve_high_confidence(self):
        decision = self.engine.evaluate(
            "approve_execution",
            {"confidence": 0.95, "risk_level": "Low"}
        )
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.APPROVED.value)
        self.assertTrue(decision.allow_execution)

    def test_pending_human_low_confidence(self):
        decision = self.engine.evaluate(
            "approve_execution",
            {"confidence": 0.60, "risk_level": "High"}
        )
        self.assertFalse(decision.allow_execution)

    def test_escalate_very_low_confidence(self):
        decision = self.engine.evaluate(
            "approve_execution",
            {"confidence": 0.20, "risk_level": "High"}
        )
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.ESCALATE.value)
        self.assertFalse(decision.allow_execution)

    def test_rate_limit_ok(self):
        decision = self.engine.evaluate("call_llm", {"calls_this_minute": 5})
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.APPROVED.value)

    def test_rate_limit_exceeded(self):
        decision = self.engine.evaluate("call_llm", {"calls_this_minute": 35})
        self.assertEqual(decision.outcome, PolicyDecisionOutcome.DENIED.value)
        self.assertFalse(decision.allow_execution)

    def test_register_custom_policy(self):
        custom = PolicyDefinition(
            name="custom_test_policy",
            action=PolicyAction.APPROVAL,
            description="Test policy.",
            parameters={"test_param": True},
        )
        self.engine.register_policy(custom)
        found = self.engine.get_policy("custom_test_policy")
        self.assertIsNotNone(found)

    def test_deactivate_policy(self):
        self.engine.deactivate("max_retries")
        p = self.engine.get_policy("max_retries")
        self.assertFalse(p.is_active)

    def test_policies_sorted_by_priority(self):
        policies = self.engine.list_policies(active_only=False)
        priorities = [p.priority for p in policies]
        self.assertEqual(priorities, sorted(priorities))

    def test_decision_has_policies_evaluated(self):
        decision = self.engine.evaluate("retry_task", {"retry_count": 0})
        self.assertGreater(len(decision.policies_evaluated), 0)


# ===========================================================================
# Test Runner
# ===========================================================================

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestGoalEngine,
        TestGoalClassifier,
        TestPlanner,
        TestTaskDecomposer,
        TestAgentRegistry,
        TestToolRegistry,
        TestExecutionContext,
        TestMemoryManager,
        TestReflectionInterface,
        TestConfidenceEngine,
        TestPolicyEngine,
    ]

    for cls in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
