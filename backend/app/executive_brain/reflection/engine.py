"""
Main Reflection Engine - Sprint 4
Coordinates Validation, Critique, Cross-Verification, Risk, Alternatives, and Confidence.
"""
import uuid
import json
import logging
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session
from app.models.eb_models import EBExecution, EBReflection, EBAlternative, EBRisk, EBValidation

from .validator import DecisionValidator
from .self_critique import SelfCritiqueEngine
from .cross_verification import CrossVerificationEngine
from .risk_analyzer import RiskAnalyzer
from .alternatives import AlternativeGenerator
from .explanation import DecisionExplainer
from .executive_summary import ExecutiveSummaryGenerator
from ..confidence_engine.v2 import MultiFactorConfidenceEngine
from ..event_bus_integration import EBEventBus

logger = logging.getLogger("executive_brain.reflection_engine")

class ReflectionEngine:
    """Orchestrates the entire Sprint 4 Reflection process."""

    @classmethod
    def reflect(cls, execution_id: str, db: Session) -> Optional[str]:
        """
        Runs the full reflection pipeline for a given execution ID.
        Returns the generated reflection_id.
        """
        logger.info(f"Starting reflection for execution: {execution_id}")
        EBEventBus.publish_reflection_started(execution_id)

        # 1. Fetch Execution Data
        execution = db.query(EBExecution).filter(EBExecution.execution_id == execution_id).first()
        if not execution or execution.status != "completed":
            logger.info("No completed execution found for reflection: %s", execution_id)
            return None

        existing = db.query(EBReflection).filter_by(execution_id=execution_id).first()
        if existing:
            return existing.reflection_id
            
        try:
            execution_data = json.loads(execution.aggregated_results_json) if execution.aggregated_results_json else {}
        except Exception as e:
            logger.error(f"Failed to parse execution data for {execution_id}: {e}")
            execution_data = {}

        # 2. Run Sub-Engines
        validations = DecisionValidator.validate(execution_data)
        critiques = SelfCritiqueEngine.critique(execution_data)
        cross_verifications = CrossVerificationEngine.verify(execution_data)
        
        # 3. Confidence Upgrade
        conf_data = MultiFactorConfidenceEngine.evaluate(execution_data, cross_verifications.get("agreement_score", 1.0))
        
        # 4. Risk & Alternatives
        risks = RiskAnalyzer.analyze(execution_data, conf_data.get("overall_confidence", 0.0))
        alternatives = AlternativeGenerator.generate(execution_data)
        
        # 5. Explanations & Summaries
        explanation = DecisionExplainer.explain(execution_data, conf_data, alternatives)
        summary = ExecutiveSummaryGenerator.generate(explanation, conf_data, risks)

        # 6. Persist to Database
        reflection_id = str(uuid.uuid4())
        
        reflection_record = EBReflection(
            reflection_id=reflection_id,
            execution_id=execution_id,
            status="completed",
            overall_confidence=conf_data.get("overall_confidence", 0.0),
            overall_risk_level=conf_data.get("risk_level", "UNKNOWN"),
            executive_summary=summary,
            decision_approved=False,
            self_critique_json=json.dumps(critiques),
            cross_verification_json=json.dumps(cross_verifications)
        )
        db.add(reflection_record)
        
        for val in validations:
            passed = val.get("passed", False)
            db.add(EBValidation(
                validation_id=str(uuid.uuid4()),
                reflection_id=reflection_id,
                validator_name=val.get("validator", "Unknown"),
                passed=passed,
                details=val.get("details", "")
            ))
            if not passed:
                EBEventBus.publish_validation_failed(execution_id, val.get("validator", "Unknown"), val.get("details", ""))
                
        for risk in risks:
            db.add(EBRisk(
                risk_id=risk.get("risk_id", str(uuid.uuid4())),
                reflection_id=reflection_id,
                category=risk.get("category", "Unknown"),
                severity=risk.get("severity", "LOW"),
                description=risk.get("description", ""),
                mitigation_strategy=risk.get("mitigation_strategy", "")
            ))
            
        for alt in alternatives:
            db.add(EBAlternative(
                alternative_id=alt.get("alternative_id", str(uuid.uuid4())),
                reflection_id=reflection_id,
                rank=alt.get("rank", 1),
                title=alt.get("title", ""),
                description=alt.get("description", ""),
                cost=alt.get("cost", 0.0),
                risk=alt.get("risk", "LOW"),
                expected_benefit=alt.get("expected_benefit", ""),
                confidence=alt.get("confidence", 0.0)
            ))
            
        db.commit()
        
        # 7. Publish Events
        EBEventBus.publish_confidence_updated(execution_id, execution.confidence_score or 0.0, conf_data.get("overall_confidence", 0.0))
        EBEventBus.publish_reflection_completed(execution_id, reflection_id, "completed")
        
        logger.info(f"Reflection completed for execution {execution_id}. ID: {reflection_id}")
        return reflection_id
