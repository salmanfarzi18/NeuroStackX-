import unittest
import json
from unittest.mock import MagicMock
from app.executive_brain.classification import EnhancedGoalClassifier, BusinessCategory, BusinessPriority, BusinessValue, RiskLevel
from app.executive_brain.planner.planner2 import PlannerEngine
from app.executive_brain.task_queue import TaskQueueService
from app.executive_brain.dependency_graph import DependencyGraph, CircularDependencyError
from app.executive_brain.agent_selector import AgentSelector
from app.executive_brain.tool_selector import ToolSelector
from app.executive_brain.plan_visualizer import PlanVisualizer
from app.executive_brain.planner_validator import PlannerValidator


class TestEnhancedGoalClassifier(unittest.TestCase):
    def test_classify_inventory_goal(self):
        meta = EnhancedGoalClassifier.classify("We need to reduce expiry across perishable goods")
        self.assertEqual(meta["category"], BusinessCategory.INVENTORY)
        self.assertEqual(meta["business_value"], BusinessValue.HIGH)

    def test_classify_finance_goal(self):
        meta = EnhancedGoalClassifier.classify("Increase profit margins on our new product lines")
        self.assertEqual(meta["category"], BusinessCategory.FINANCE)

    def test_classify_priority(self):
        meta = EnhancedGoalClassifier.classify("URGENT: optimize warehouse layout immediately")
        self.assertEqual(meta["priority"], BusinessPriority.CRITICAL)


class TestPlannerEngine(unittest.TestCase):
    def setUp(self):
        self.engine = PlannerEngine()

    def test_plan_generation_inventory(self):
        plan = self.engine.plan("Reduce expiry")
        self.assertEqual(plan.category, BusinessCategory.INVENTORY)
        self.assertTrue(plan.total_tasks > 0)
        self.assertTrue(plan.estimated_total_seconds > 0)

    def test_plan_has_valid_modes(self):
        plan = self.engine.plan("Reduce expiry")
        for task in plan.tasks:
            self.assertIn(task.execution_mode, ["sequential", "parallel", "conditional", "dependent"])


class TestTaskQueueService(unittest.TestCase):
    def setUp(self):
        self.queue = TaskQueueService()
        self.task_dict = {
            "task_id": "t1",
            "plan_id": "p1",
            "goal_id": "g1",
            "title": "Test Task",
            "order_index": 0
        }

    def test_enqueue_and_retrieve_memory(self):
        tid = self.queue.enqueue(self.task_dict)
        self.assertEqual(tid, "t1")
        task = self.queue.get_by_task_id("t1")
        self.assertIsNotNone(task)
        self.assertEqual(task["title"], "Test Task")

    def test_update_status(self):
        self.queue.enqueue(self.task_dict)
        self.queue.update_status("t1", "running")
        task = self.queue.get_by_task_id("t1")
        self.assertEqual(task["status"], "running")


class TestDependencyGraph(unittest.TestCase):
    def setUp(self):
        self.graph = DependencyGraph()

    def test_topological_sort_linear(self):
        tasks = [
            {"task_id": "A", "title": "A", "dependencies": []},
            {"task_id": "B", "title": "B", "dependencies": ["A"]},
            {"task_id": "C", "title": "C", "dependencies": ["B"]}
        ]
        self.graph.add_nodes_from_tasks(tasks)
        order = self.graph.topological_order()
        self.assertEqual(order, ["A", "B", "C"])

    def test_circular_dependency_detection(self):
        tasks = [
            {"task_id": "A", "title": "A", "dependencies": ["C"]},
            {"task_id": "B", "title": "B", "dependencies": ["A"]},
            {"task_id": "C", "title": "C", "dependencies": ["B"]}
        ]
        self.graph.add_nodes_from_tasks(tasks)
        with self.assertRaises(CircularDependencyError):
            self.graph.topological_order()

        cycles = self.graph.detect_cycles()
        self.assertTrue(len(cycles) > 0)


class TestAgentSelector(unittest.TestCase):
    def setUp(self):
        self.selector = AgentSelector()

    def test_select_valid_capability(self):
        result = self.selector.select("inventory")
        self.assertIsNotNone(result.selected_id)
        self.assertTrue(result.score > 0)

    def test_select_unknown_capability(self):
        result = self.selector.select("non_existent_capability_xyz")
        self.assertIsNone(result.selected_id)


class TestToolSelector(unittest.TestCase):
    def setUp(self):
        self.selector = ToolSelector()

    def test_select_valid_capability(self):
        result = self.selector.select("database")
        self.assertIsNotNone(result.selected_id)
        self.assertTrue(result.score > 0)


class TestPlannerValidator(unittest.TestCase):
    def setUp(self):
        self.validator = PlannerValidator()

    def test_validate_clean_plan(self):
        plan_dict = {
            "plan_id": "p1",
            "goal_id": "g1",
            "category": "inventory",
            "tasks": [
                {
                    "task_id": "t1",
                    "title": "T1",
                    "dependencies": [],
                    "required_agent_capability": "inventory",
                    "required_tool_capability": "database"
                }
            ]
        }
        report = self.validator.validate(plan_dict, {"confidence": 1.0})
        self.assertTrue(report.passed)
        self.assertEqual(len(report.issues), 0)

    def test_validate_circular_deps(self):
        plan_dict = {
            "plan_id": "p1",
            "goal_id": "g1",
            "tasks": [
                {"task_id": "t1", "title": "T1", "dependencies": ["t2"]},
                {"task_id": "t2", "title": "T2", "dependencies": ["t1"]}
            ]
        }
        report = self.validator.validate(plan_dict)
        self.assertFalse(report.passed)
        self.assertTrue(any(i.check == "circular_dependencies" for i in report.issues))


class TestPlanVisualizer(unittest.TestCase):
    def test_to_json(self):
        plan_dict = {
            "tasks": [
                {"task_id": "t1", "title": "T1", "dependencies": [], "execution_mode": "sequential"}
            ]
        }
        viz = PlanVisualizer.to_json(plan_dict)
        self.assertIn("nodes", viz)
        self.assertIn("edges", viz)
        self.assertEqual(len(viz["nodes"]), 1)

    def test_to_timeline(self):
        plan_dict = {
            "tasks": [
                {"task_id": "t1", "title": "T1", "estimated_duration_seconds": 10},
                {"task_id": "t2", "title": "T2", "dependencies": ["t1"], "estimated_duration_seconds": 20}
            ]
        }
        timeline = PlanVisualizer.to_timeline(plan_dict)
        self.assertEqual(len(timeline), 2)
        self.assertEqual(timeline[0]["start_seconds"], 0)
        self.assertEqual(timeline[0]["end_seconds"], 10)
        self.assertEqual(timeline[1]["start_seconds"], 10)
        self.assertEqual(timeline[1]["end_seconds"], 30)

if __name__ == "__main__":
    unittest.main()
