"""
Executive Brain Confidence Engine
Unified confidence scoring interface for all Executive Brain agents.
Wraps the existing predictive_intelligence ConfidenceEngine and extends it
with context-aware scoring.
"""
from __future__ import annotations
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("executive_brain.confidence_engine")


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


@dataclass
class ConfidenceScore:
    """Structured confidence scoring result."""
    value: float          # 0.0–100.0 (percentile scale for compatibility)
    level: RiskLevel
    rationale: str
    data_points: int = 0
    variance: float = 0.0
    source: str = "executive_brain"

    @property
    def normalised(self) -> float:
        """Returns value on 0.0–1.0 scale."""
        return round(self.value / 100.0, 4)

    @property
    def is_reliable(self) -> bool:
        """True when confidence is High or above (≥65%)."""
        return self.value >= 65.0


class ConfidenceEngine:
    """
    Unified confidence scoring interface for the Executive Brain.

    Provides:
    - score_from_data()     : Data-volume + variance based scoring
                              (delegates to existing predictive ConfidenceEngine).
    - score_from_context()  : Aggregate score across multiple sub-scores.
    - aggregate()           : Weighted average of multiple ConfidenceScores.
    """

    def __init__(self) -> None:
        # Attempt to load the existing engine; fall back gracefully
        try:
            from app.agents.predictive_intelligence.confidence_engine import (
                ConfidenceEngine as PredictiveConfidenceEngine,
            )
            self._predictive_engine = PredictiveConfidenceEngine
            logger.info(
                "ConfidenceEngine: delegating to PredictiveConfidenceEngine."
            )
        except ImportError:
            self._predictive_engine = None
            logger.warning(
                "PredictiveConfidenceEngine not available; using built-in scorer."
            )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score_from_data(
        self, data_points: int, variance: float = 0.0
    ) -> ConfidenceScore:
        """
        Compute confidence from historical data volume and variance.
        Delegates to predictive_intelligence.ConfidenceEngine when available.

        Args:
            data_points: Number of historical data samples.
            variance:    Statistical variance of the data (0.0 = perfect).

        Returns:
            ConfidenceScore with value, level, and rationale.
        """
        if self._predictive_engine is not None:
            value, risk_str, rationale = self._predictive_engine.calculate_confidence(
                data_points_count=data_points,
                variance=variance,
            )
            level = RiskLevel(risk_str)
        else:
            value, level, rationale = self._built_in_score(data_points, variance)

        return ConfidenceScore(
            value=float(value),
            level=level,
            rationale=rationale,
            data_points=data_points,
            variance=variance,
            source="predictive_engine" if self._predictive_engine else "built_in",
        )

    def score_from_context(
        self,
        sub_scores: List[float],
        weights: Optional[List[float]] = None,
    ) -> ConfidenceScore:
        """
        Aggregate multiple confidence values into a single score.

        Args:
            sub_scores: List of confidence values (0.0–100.0 each).
            weights:    Optional weight per score (equal weights if None).

        Returns:
            Weighted average ConfidenceScore.
        """
        if not sub_scores:
            return ConfidenceScore(
                value=0.0,
                level=RiskLevel.CRITICAL,
                rationale="No sub-scores provided.",
                source="executive_brain",
            )

        if weights is None:
            weights = [1.0] * len(sub_scores)

        if len(weights) != len(sub_scores):
            raise ValueError("weights and sub_scores must have the same length.")

        total_weight = sum(weights)
        weighted_sum = sum(s * w for s, w in zip(sub_scores, weights))
        value = round(weighted_sum / total_weight, 1)
        level = self._value_to_risk(value)
        rationale = (
            f"Weighted aggregate of {len(sub_scores)} sub-scores. "
            f"Range: [{min(sub_scores):.1f}, {max(sub_scores):.1f}]."
        )

        return ConfidenceScore(
            value=value,
            level=level,
            rationale=rationale,
            source="executive_brain",
        )

    def aggregate(
        self,
        scores: List[ConfidenceScore],
        weights: Optional[List[float]] = None,
    ) -> ConfidenceScore:
        """Convenience: aggregate a list of ConfidenceScore objects."""
        return self.score_from_context(
            sub_scores=[s.value for s in scores],
            weights=weights,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _built_in_score(
        data_points: int, variance: float
    ):
        """Fallback scorer when predictive engine is unavailable."""
        if data_points == 0:
            return 0.0, RiskLevel.CRITICAL, "No historical data available."
        if data_points < 5:
            base = 40.0
            rationale = "Low Data Depth. High margin of error."
        elif data_points < 20:
            base = 75.0
            rationale = "Moderate Data Volume. Reliable for general trends."
        else:
            base = 92.0
            rationale = "High Data Volume. Strong historical evidence."

        penalty = min(20.0, variance * 10.0)
        value = round(max(10.0, min(100.0, base - penalty)), 1)
        level = ConfidenceEngine._value_to_risk(value)
        return value, level, rationale

    @staticmethod
    def _value_to_risk(value: float) -> RiskLevel:
        if value >= 85.0:
            return RiskLevel.LOW
        elif value >= 65.0:
            return RiskLevel.MEDIUM
        elif value >= 40.0:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL
