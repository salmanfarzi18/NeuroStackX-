"""
Event Bus Integration - Sprint 3
Publishes standardized execution events to the system EventBus.
"""
from datetime import datetime
from typing import Any, Dict, Optional
import logging

from app.iot.event_bus import EventBus

logger = logging.getLogger("executive_brain.event_bus")

class EBEventBus:
    """Wrapper to publish Executive Brain events to the global EventBus."""

    @staticmethod
    def _publish(event_type: str, payload: Dict[str, Any]) -> None:
        payload["timestamp"] = datetime.utcnow().isoformat()
        payload["source"] = "executive_brain"
        # Publish using global event bus (which bridges to websockets etc.)
        EventBus.publish(f"EB_{event_type.upper()}", payload)
        logger.debug("Published EB event: EB_%s", event_type.upper())

    @classmethod
    def publish_execution_started(cls, execution_id: str, plan_id: str, goal_id: str) -> None:
        cls._publish("EXECUTION_STARTED", {
            "execution_id": execution_id,
            "plan_id": plan_id,
            "goal_id": goal_id
        })

    @classmethod
    def publish_execution_completed(cls, execution_id: str, status: str, results: Dict[str, Any]) -> None:
        cls._publish("EXECUTION_COMPLETED", {
            "execution_id": execution_id,
            "status": status,
            "results_summary": "Included" if results else "Empty"
        })

    @classmethod
    def publish_task_started(cls, execution_id: str, task_id: str, agent: Optional[str]) -> None:
        cls._publish("TASK_STARTED", {
            "execution_id": execution_id,
            "task_id": task_id,
            "agent": agent
        })

    @classmethod
    def publish_task_completed(cls, execution_id: str, task_id: str, result: Any) -> None:
        cls._publish("TASK_COMPLETED", {
            "execution_id": execution_id,
            "task_id": task_id
        })

    @classmethod
    def publish_task_failed(cls, execution_id: str, task_id: str, error: str) -> None:
        cls._publish("TASK_FAILED", {
            "execution_id": execution_id,
            "task_id": task_id,
            "error": error
        })
        
    @classmethod
    def publish_safe_mode_alert(cls, execution_id: str, task_id: str, attempt: str) -> None:
        cls._publish("SAFE_MODE_ALERT", {
            "execution_id": execution_id,
            "task_id": task_id,
            "alert": f"Blocked unsafe execution: {attempt}"
        })

    # -------------------------------------------------------------------------
    # Sprint 4: Reflection Events
    # -------------------------------------------------------------------------
    
    @classmethod
    def publish_reflection_started(cls, execution_id: str) -> None:
        cls._publish("REFLECTION_STARTED", {"execution_id": execution_id})
        
    @classmethod
    def publish_reflection_completed(cls, execution_id: str, reflection_id: str, status: str) -> None:
        cls._publish("REFLECTION_COMPLETED", {
            "execution_id": execution_id,
            "reflection_id": reflection_id,
            "status": status
        })
        
    @classmethod
    def publish_validation_failed(cls, execution_id: str, validator_name: str, details: str) -> None:
        cls._publish("VALIDATION_FAILED", {
            "execution_id": execution_id,
            "validator": validator_name,
            "details": details
        })
        
    @classmethod
    def publish_confidence_updated(cls, execution_id: str, old_score: float, new_score: float) -> None:
        cls._publish("CONFIDENCE_UPDATED", {
            "execution_id": execution_id,
            "old_score": old_score,
            "new_score": new_score
        })
        
    @classmethod
    def publish_decision_approved(cls, execution_id: str, reflection_id: str) -> None:
        cls._publish("DECISION_APPROVED", {
            "execution_id": execution_id,
            "reflection_id": reflection_id
        })
        
    @classmethod
    def publish_decision_rejected(cls, execution_id: str, reflection_id: str, reason: str) -> None:
        cls._publish("DECISION_REJECTED", {
            "execution_id": execution_id,
            "reflection_id": reflection_id,
            "reason": reason
        })

    # -------------------------------------------------------------------------
    # Sprint 5: Learning Events
    # -------------------------------------------------------------------------
    
    @classmethod
    def publish_learning_started(cls, execution_id: str) -> None:
        cls._publish("LEARNING_STARTED", {"execution_id": execution_id})
        
    @classmethod
    def publish_learning_completed(cls, execution_id: str, experience_id: str) -> None:
        cls._publish("LEARNING_COMPLETED", {
            "execution_id": execution_id,
            "experience_id": experience_id
        })
        
    @classmethod
    def publish_policy_updated(cls, policy_id: str, category: str) -> None:
        cls._publish("POLICY_UPDATED", {
            "policy_id": policy_id,
            "category": category
        })
        
    @classmethod
    def publish_agent_performance_updated(cls, agent_name: str, success_rate: float) -> None:
        cls._publish("AGENT_PERFORMANCE_UPDATED", {
            "agent_name": agent_name,
            "success_rate": success_rate
        })

    # -------------------------------------------------------------------------
    # Sprint 6: MACF Events
    # -------------------------------------------------------------------------

    @classmethod
    def publish_collaboration_started(cls, conversation_id: str, topic: str) -> None:
        cls._publish("COLLABORATION_STARTED", {"conversation_id": conversation_id, "topic": topic})

    @classmethod
    def publish_message_sent(cls, message_id: str, sender: str, receiver: str, msg_type: str) -> None:
        cls._publish("MESSAGE_SENT", {"message_id": message_id, "sender": sender, "receiver": receiver, "type": msg_type})

    @classmethod
    def publish_delegation_created(cls, delegation_id: str, delegator: str, delegatee: str) -> None:
        cls._publish("DELEGATION_CREATED", {"delegation_id": delegation_id, "delegator": delegator, "delegatee": delegatee})

    @classmethod
    def publish_delegation_completed(cls, delegation_id: str, status: str) -> None:
        cls._publish("DELEGATION_COMPLETED", {"delegation_id": delegation_id, "status": status})

    @classmethod
    def publish_peer_review_started(cls, review_id: str, author: str, reviewer: str) -> None:
        cls._publish("PEER_REVIEW_STARTED", {"review_id": review_id, "author": author, "reviewer": reviewer})

    @classmethod
    def publish_peer_review_completed(cls, review_id: str, status: str) -> None:
        cls._publish("PEER_REVIEW_COMPLETED", {"review_id": review_id, "status": status})

    @classmethod
    def publish_vote_started(cls, vote_id: str, issue: str) -> None:
        cls._publish("VOTE_STARTED", {"vote_id": vote_id, "issue": issue})

    @classmethod
    def publish_vote_completed(cls, vote_id: str, winner: str) -> None:
        cls._publish("VOTE_COMPLETED", {"vote_id": vote_id, "winner": winner})

    @classmethod
    def publish_conflict_detected(cls, conflict_id: str, parties: list) -> None:
        cls._publish("CONFLICT_DETECTED", {"conflict_id": conflict_id, "parties": parties})

    @classmethod
    def publish_conflict_resolved(cls, conflict_id: str, strategy: str) -> None:
        cls._publish("CONFLICT_RESOLVED", {"conflict_id": conflict_id, "strategy": strategy})

    @classmethod
    def publish_negotiation_started(cls, negotiation_id: str, topic: str) -> None:
        cls._publish("NEGOTIATION_STARTED", {"negotiation_id": negotiation_id, "topic": topic})

    @classmethod
    def publish_negotiation_completed(cls, negotiation_id: str, status: str) -> None:
        cls._publish("NEGOTIATION_COMPLETED", {"negotiation_id": negotiation_id, "status": status})

    @classmethod
    def publish_team_created(cls, team_id: str, purpose: str) -> None:
        cls._publish("TEAM_CREATED", {"team_id": team_id, "purpose": purpose})

    @classmethod
    def publish_team_closed(cls, team_id: str) -> None:
        cls._publish("TEAM_CLOSED", {"team_id": team_id})

    # -------------------------------------------------------------------------
    # Sprint 7: Governance Events
    # -------------------------------------------------------------------------

    @classmethod
    def publish_approval_required(cls, approval_id: str, risk_level: str) -> None:
        cls._publish("APPROVAL_REQUIRED", {"approval_id": approval_id, "risk_level": risk_level})

    @classmethod
    def publish_approval_granted(cls, approval_id: str, actor: str) -> None:
        cls._publish("APPROVAL_GRANTED", {"approval_id": approval_id, "actor": actor})

    @classmethod
    def publish_approval_rejected(cls, approval_id: str, actor: str, reason: str) -> None:
        cls._publish("APPROVAL_REJECTED", {"approval_id": approval_id, "actor": actor, "reason": reason})

    @classmethod
    def publish_escalation_triggered(cls, approval_id: str, target_role: str, reason: str) -> None:
        cls._publish("ESCALATION_TRIGGERED", {"approval_id": approval_id, "target_role": target_role, "reason": reason})

    @classmethod
    def publish_policy_violation(cls, policy_id: str, details: str) -> None:
        cls._publish("POLICY_VIOLATION", {"policy_id": policy_id, "details": details})

    @classmethod
    def publish_compliance_failure(cls, goal_id: str, policy_id: str) -> None:
        cls._publish("COMPLIANCE_FAILURE", {"goal_id": goal_id, "policy_id": policy_id})

    @classmethod
    def publish_risk_increased(cls, goal_id: str, new_risk_level: str) -> None:
        cls._publish("RISK_INCREASED", {"goal_id": goal_id, "new_risk_level": new_risk_level})

