"""
Policy Engine
Defines and evaluates policies for approvals, retries, escalation,
and execution limits. Sprint 1: policy definitions and evaluation logic only.
No connection to business logic or autonomous enforcement.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional

from ..schemas.policy_schemas import (
    PolicyDefinition, PolicyDecision,
    PolicyAction, PolicyDecisionOutcome,
)

logger = logging.getLogger("executive_brain.policy_engine")


# ---------------------------------------------------------------------------
# Built-in Policy Definitions
# ---------------------------------------------------------------------------

BUILT_IN_POLICIES: List[PolicyDefinition] = [
    PolicyDefinition(
        name="max_retries",
        action=PolicyAction.RETRY,
        description="Maximum number of task retries before abandonment.",
        parameters={"max": 3},
        priority=10,
    ),
    PolicyDefinition(
        name="escalation_confidence_threshold",
        action=PolicyAction.ESCALATION,
        description="Escalate to human when confidence drops below threshold.",
        parameters={"threshold": 0.40},
        priority=20,
    ),
    PolicyDefinition(
        name="auto_approve_low_risk",
        action=PolicyAction.APPROVAL,
        description="Automatically approve tasks with confidence ≥ 0.85 and risk level LOW.",
        parameters={"min_confidence": 0.85, "allowed_risk_levels": ["Low"]},
        priority=30,
    ),
    PolicyDefinition(
        name="execution_timeout",
        action=PolicyAction.TIMEOUT,
        description="Maximum wall-clock seconds allowed for a single task execution.",
        parameters={"timeout_seconds": 300},
        priority=40,
    ),
    PolicyDefinition(
        name="max_parallel_tasks",
        action=PolicyAction.EXECUTION_LIMIT,
        description="Maximum number of tasks that may run concurrently.",
        parameters={"max": 5},
        priority=50,
    ),
    PolicyDefinition(
        name="rate_limit_llm_calls",
        action=PolicyAction.RATE_LIMIT,
        description="Maximum LLM API calls per minute to avoid quota exhaustion.",
        parameters={"max_calls_per_minute": 30},
        priority=60,
    ),
]


class PolicyEngine:
    """
    Evaluates actions against registered policies and returns a decision.

    Sprint 1 scope:
    - Policy storage and retrieval.
    - Evaluation of standard policy types.
    - No autonomous enforcement or business logic.

    Use PolicyEngine.instance() for the shared singleton.
    """

    _instance: Optional["PolicyEngine"] = None

    def __init__(self) -> None:
        self._policies: Dict[str, PolicyDefinition] = {}
        self._load_built_ins()
        logger.info("PolicyEngine initialised with %d built-in policies.", len(self._policies))

    @classmethod
    def instance(cls) -> "PolicyEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ------------------------------------------------------------------
    # Policy Management
    # ------------------------------------------------------------------

    def register_policy(self, policy: PolicyDefinition) -> None:
        """Add or update a policy in the engine."""
        self._policies[policy.name] = policy
        logger.info("Policy registered | name=%s action=%s", policy.name, policy.action)

    def get_policy(self, name: str) -> Optional[PolicyDefinition]:
        return self._policies.get(name)

    def list_policies(
        self, action_filter: Optional[PolicyAction] = None, active_only: bool = True
    ) -> List[PolicyDefinition]:
        policies = list(self._policies.values())
        if active_only:
            policies = [p for p in policies if p.is_active]
        if action_filter:
            policies = [p for p in policies if p.action == action_filter.value]
        return sorted(policies, key=lambda p: p.priority)

    def deactivate(self, name: str) -> bool:
        if name in self._policies:
            self._policies[name].is_active = False
            return True
        return False

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------

    def evaluate(
        self,
        action_requested: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> PolicyDecision:
        """
        Evaluate the requested action against all active policies.

        Args:
            action_requested: A string identifying the action (e.g. 'retry_task',
                              'approve_execution', 'call_llm').
            context:          Optional key-value context (e.g. confidence, retry_count).

        Returns:
            PolicyDecision with outcome and allow_execution flag.
        """
        ctx = context or {}
        evaluated: List[str] = []
        outcome = PolicyDecisionOutcome.APPROVED
        reason = "No matching policy; defaulting to APPROVED."
        allow = True

        # Evaluate retry policies
        if "retry" in action_requested.lower():
            retry_count = int(ctx.get("retry_count", 0))
            max_retries = int(
                self._get_param("max_retries", "max", 3)
            )
            evaluated.append("max_retries")
            if retry_count >= max_retries:
                outcome = PolicyDecisionOutcome.RETRY_EXHAUSTED
                allow = False
                reason = (
                    f"Retry limit reached ({retry_count}/{max_retries}). "
                    "Task should be abandoned or escalated."
                )
            else:
                outcome = PolicyDecisionOutcome.RETRY_ALLOWED
                reason = f"Retry allowed ({retry_count}/{max_retries})."

        # Evaluate approval policies
        elif "approve" in action_requested.lower() or "execute" in action_requested.lower():
            confidence = float(ctx.get("confidence", 0.0))
            risk_level = str(ctx.get("risk_level", "High"))
            min_conf = float(
                self._get_param("auto_approve_low_risk", "min_confidence", 0.85)
            )
            allowed_risks: List[str] = list(
                self._get_param("auto_approve_low_risk", "allowed_risk_levels", ["Low"])
            )
            evaluated.append("auto_approve_low_risk")

            if confidence >= min_conf and risk_level in allowed_risks:
                outcome = PolicyDecisionOutcome.APPROVED
                allow = True
                reason = (
                    f"Auto-approved: confidence={confidence:.2f} ≥ {min_conf}, "
                    f"risk_level='{risk_level}' is in allowed list."
                )
            else:
                outcome = PolicyDecisionOutcome.PENDING_HUMAN
                allow = False
                reason = (
                    f"Human approval required: confidence={confidence:.2f} < {min_conf} "
                    f"or risk_level='{risk_level}' not in {allowed_risks}."
                )

            # Also check escalation threshold
            threshold = float(
                self._get_param("escalation_confidence_threshold", "threshold", 0.40)
            )
            evaluated.append("escalation_confidence_threshold")
            if confidence < threshold:
                outcome = PolicyDecisionOutcome.ESCALATE
                allow = False
                reason = (
                    f"Escalation required: confidence={confidence:.2f} "
                    f"< escalation_threshold={threshold}."
                )

        # Rate limit check
        elif "llm" in action_requested.lower() or "rate" in action_requested.lower():
            calls = int(ctx.get("calls_this_minute", 0))
            max_calls = int(
                self._get_param("rate_limit_llm_calls", "max_calls_per_minute", 30)
            )
            evaluated.append("rate_limit_llm_calls")
            if calls >= max_calls:
                outcome = PolicyDecisionOutcome.DENIED
                allow = False
                reason = f"Rate limit exceeded: {calls}/{max_calls} calls this minute."
            else:
                outcome = PolicyDecisionOutcome.APPROVED
                reason = f"Rate limit OK: {calls}/{max_calls} calls this minute."

        decision = PolicyDecision(
            action_requested=action_requested,
            policies_evaluated=evaluated,
            outcome=outcome,
            reason=reason,
            allow_execution=allow,
            metadata=ctx,
        )
        logger.info(
            "Policy evaluated | action=%s outcome=%s allow=%s",
            action_requested, outcome, allow
        )
        return decision

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _load_built_ins(self) -> None:
        for policy in BUILT_IN_POLICIES:
            self._policies[policy.name] = policy

    def _get_param(self, policy_name: str, param_key: str, default: Any) -> Any:
        policy = self._policies.get(policy_name)
        if policy and policy.is_active:
            return policy.parameters.get(param_key, default)
        return default
