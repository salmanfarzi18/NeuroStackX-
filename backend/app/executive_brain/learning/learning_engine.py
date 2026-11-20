"""
Enterprise Learning Engine
Orchestrates continuous learning after reflection. Updates memory and policies, never modifies business data.
"""
from typing import Dict, Any, Optional
import json
import logging
from sqlalchemy.orm import Session
from app.models.eb_models import EBExecution, EBReflection
from app.executive_brain.event_bus_integration import EBEventBus
from app.executive_brain.learning.experience_repository import ExperienceRepository
from app.executive_brain.learning.memory_evolution import MemoryEvolution
from app.executive_brain.learning.confidence_calibration import ConfidenceCalibration
from app.executive_brain.learning.planner_improvement import PlannerImprovement
from app.executive_brain.learning.policy_learning import PolicyLearning
from app.executive_brain.learning.performance_tracking import PerformanceTracking
from app.executive_brain.learning.knowledge_graph_evolution import KnowledgeGraphEvolution

logger = logging.getLogger("executive_brain.learning_engine")

class LearningEngine:
    @staticmethod
    def learn(execution_id: str, db: Session) -> Optional[Dict[str, Any]]:
        """
        Executes the learning pipeline for a given execution run.
        """
        logger.info(f"Starting Learning Pipeline for execution: {execution_id}")
        EBEventBus.publish_learning_started(execution_id)
        
        # 1. Fetch Execution and Reflection
        execution = db.query(EBExecution).filter(EBExecution.execution_id == execution_id).first()
        reflection = db.query(EBReflection).filter(EBReflection.execution_id == execution_id).first()
        
        if not execution or not reflection:
            logger.error(f"Cannot learn: Missing execution or reflection data for {execution_id}")
            return None
            
        execution_results = json.loads(execution.aggregated_results_json or "{}")
        success = (execution.status == "completed")
        
        # 2. Extract Business Context (dummy context for now)
        business_context = json.dumps({"category": "inventory", "action": "optimization"})
        
        # 3. Store Experience
        experience = ExperienceRepository.store_experience(
            db=db,
            execution_id=execution.execution_id,
            goal_id=execution.goal_id,
            plan_id=execution.plan_id,
            reflection_id=reflection.reflection_id,
            success=success,
            confidence_score=reflection.overall_confidence,
            risk_level=reflection.overall_risk_level,
            business_context_json=business_context
        )
        
        # 4. Memory Evolution
        memory_updates = MemoryEvolution.evolve_memory(execution_results, {"confidence": reflection.overall_confidence})
        
        # 5. Confidence Calibration
        calibration = ConfidenceCalibration.calibrate(execution.confidence_score, success)
        
        # 6. Planner Improvement
        planner_feedback = PlannerImprovement.suggest_improvements(execution_results)
        
        # 7. Policy Learning
        policies = PolicyLearning.extract_and_store_policies(db, execution_results)
        
        # 8. Performance Tracking (Dummy agent/tool tracking based on execution)
        # In reality, this would iterate through task runs, but for Sprint 5 we mock based on the overall run
        PerformanceTracking.update_agent_performance(db, "Inventory_Agent", success, duration_seconds=12.5)
        PerformanceTracking.update_tool_performance(db, "YOLO_Vision", success, latency_ms=450.0)
        
        # 9. Knowledge Graph Evolution
        kg_relations = KnowledgeGraphEvolution.evolve_graph(execution_results)
        
        EBEventBus.publish_learning_completed(execution_id, experience.experience_id)
        for p in policies:
            EBEventBus.publish_policy_updated(p.policy_id, p.category)
            
        logger.info(f"Learning completed for execution {execution_id}")
        
        return {
            "experience_id": experience.experience_id,
            "memory_updates": memory_updates,
            "confidence_calibration": calibration,
            "planner_improvements": planner_feedback,
            "learned_policies": [p.description for p in policies],
            "knowledge_graph_updates": kg_relations
        }
