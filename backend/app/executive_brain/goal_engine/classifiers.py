"""
Goal Engine – Classifiers
Keyword and heuristic-based goal category classifiers.
"""
from __future__ import annotations
import re
from typing import Tuple
from ..schemas.goal_schemas import GoalCategory, GoalPriority


# ---------------------------------------------------------------------------
# Keyword maps: category → list of signal words
# ---------------------------------------------------------------------------
_CATEGORY_KEYWORDS: dict[GoalCategory, list[str]] = {
    GoalCategory.INVENTORY: [
        "inventory", "stock", "warehouse", "shelf", "sku", "reorder",
        "replenish", "safety stock", "buffer", "level", "quantity",
        "stockout", "overstock", "balance", "bin", "location",
    ],
    GoalCategory.VISION: [
        "vision", "camera", "image", "photo", "detect", "detection",
        "yolo", "ocr", "barcode", "qr", "scan", "capture",
        "visual", "annotate", "label", "bounding box",
    ],
    GoalCategory.PREDICTION: [
        "predict", "forecast", "demand", "trend", "model", "ml",
        "machine learning", "ai", "neural", "regression", "classification",
        "probability", "future", "estimate", "anticipat",
    ],
    GoalCategory.IOT: [
        "iot", "sensor", "temperature", "humidity", "device", "mqtt",
        "alert", "threshold", "telemetry", "hardware", "hal",
        "gateway", "signal", "real-time", "realtime",
    ],
    GoalCategory.BUSINESS_INTELLIGENCE: [
        "report", "dashboard", "kpi", "metric", "insight", "analytics",
        "business intelligence", "bi", "chart", "graph", "summary",
        "revenue", "profit", "cost", "finance", "financial",
    ],
    GoalCategory.DEMAND: [
        "demand", "sales", "consumption", "velocity", "seasonal",
        "promotion", "marketing", "campaign",
    ],
    GoalCategory.RISK: [
        "risk", "expiry", "expired", "spoilage", "hazard", "alert",
        "critical", "shortage", "excess", "loss",
    ],
    GoalCategory.COST: [
        "cost", "price", "budget", "spend", "saving", "reduce cost",
        "optimize cost", "margin", "pricing",
    ],
    GoalCategory.PROCUREMENT: [
        "procure", "procurement", "purchase", "supplier", "vendor",
        "order", "lead time", "rfq", "sourcing",
    ],
}

_PRIORITY_KEYWORDS: dict[GoalPriority, list[str]] = {
    GoalPriority.CRITICAL: [
        "urgent", "critical", "emergency", "immediately", "now",
        "asap", "outage", "down", "failure", "breach",
    ],
    GoalPriority.HIGH: [
        "high priority", "important", "soon", "today", "this week",
        "escalate", "fast",
    ],
    GoalPriority.LOW: [
        "when possible", "low priority", "background", "deferred",
        "nice to have", "eventually",
    ],
}


def _score_text(text: str, keywords: list[str]) -> int:
    """Count how many keyword phrases appear in the lowercased text."""
    lower = text.lower()
    return sum(1 for kw in keywords if kw in lower)


class GoalClassifier:
    """
    Heuristic keyword-based classifier for goal category and priority.
    Stateless: all methods are class-level.
    """

    @classmethod
    def classify_category(cls, goal_text: str) -> Tuple[GoalCategory, float]:
        """
        Returns (category, confidence) where confidence is in [0.0, 1.0].
        Defaults to GoalCategory.UNKNOWN with 0.0 confidence when no signals fire.
        """
        scores: dict[GoalCategory, int] = {}
        for cat, keywords in _CATEGORY_KEYWORDS.items():
            score = _score_text(goal_text, keywords)
            if score > 0:
                scores[cat] = score

        if not scores:
            return GoalCategory.UNKNOWN, 0.0

        # Sort by score descending
        sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top_cat, top_score = sorted_cats[0]

        # If more than one category fires with similar scores → multi-domain
        if len(sorted_cats) >= 2 and sorted_cats[1][1] >= top_score * 0.7:
            return GoalCategory.MULTI_DOMAIN, 0.75

        # Normalised confidence: cap at 0.99 to reflect heuristic nature
        total_signals = sum(scores.values())
        confidence = round(min(0.99, top_score / max(total_signals, 1)), 2)
        return top_cat, confidence

    @classmethod
    def classify_priority(cls, goal_text: str) -> GoalPriority:
        """
        Assigns a GoalPriority based on urgency keywords.
        Defaults to MEDIUM when no signal is found.
        """
        for priority in [GoalPriority.CRITICAL, GoalPriority.HIGH, GoalPriority.LOW]:
            keywords = _PRIORITY_KEYWORDS.get(priority, [])
            if _score_text(goal_text, keywords) > 0:
                return priority
        return GoalPriority.MEDIUM
