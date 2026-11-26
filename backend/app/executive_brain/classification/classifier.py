"""
Goal Classification Engine – Sprint 2
Enhanced 8-domain business classifier with business metadata.
"""
from __future__ import annotations
import re
import uuid
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

logger = logging.getLogger("executive_brain.classification")


# ---------------------------------------------------------------------------
# Domain Taxonomy
# ---------------------------------------------------------------------------

class BusinessCategory:
    INVENTORY = "inventory"
    FINANCE = "finance"
    VISION = "vision"
    SUPPLY_CHAIN = "supply_chain"
    PROMOTION = "promotion"
    IOT = "iot"
    SECURITY = "security"
    BUSINESS_INTELLIGENCE = "business_intelligence"
    MULTI_DOMAIN = "multi_domain"
    UNKNOWN = "unknown"


class BusinessPriority:
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class BusinessValue:
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskLevel:
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ---------------------------------------------------------------------------
# Category Keyword Map (domain → keywords with weights)
# ---------------------------------------------------------------------------

CATEGORY_KEYWORDS: Dict[str, List[Tuple[str, float]]] = {
    BusinessCategory.INVENTORY: [
        ("stock", 1.0), ("inventory", 1.0), ("reorder", 1.0), ("shelf", 0.9),
        ("sku", 1.0), ("safety stock", 1.0), ("replenish", 0.9), ("warehouse stock", 1.0),
        ("expiry", 1.0), ("expire", 1.0), ("expired", 1.0), ("perishable", 0.9),
        ("batch", 0.8), ("fifo", 0.9), ("slow moving", 0.9), ("fast moving", 0.9),
        ("transfer inventory", 1.0), ("move inventory", 0.9), ("optimize warehouse", 1.0),
        ("reduce expiry", 1.0), ("stock level", 1.0), ("clearance", 0.8),
        ("overstock", 0.9), ("understock", 0.9), ("dead stock", 0.9),
    ],
    BusinessCategory.FINANCE: [
        ("profit", 1.0), ("revenue", 1.0), ("cost", 0.9), ("margin", 1.0),
        ("budget", 1.0), ("financial", 1.0), ("expense", 0.9), ("pricing", 0.9),
        ("reduce cost", 1.0), ("increase profit", 1.0), ("savings", 0.9),
        ("roi", 1.0), ("cash flow", 1.0), ("invoice", 0.8), ("payment", 0.8),
        ("p&l", 1.0), ("gross margin", 1.0), ("net profit", 1.0),
        ("board meeting", 0.8), ("quarterly", 0.7), ("annual report", 0.9),
        ("financial impact", 0.9), ("reduce procurement cost", 1.0),
    ],
    BusinessCategory.VISION: [
        ("camera", 1.0), ("yolo", 1.0), ("detect", 0.8), ("ocr", 1.0),
        ("barcode", 1.0), ("scan", 0.8), ("image", 0.9), ("photo", 0.8),
        ("vision", 1.0), ("visual", 0.9), ("object detection", 1.0),
        ("bounding box", 1.0), ("label", 0.8), ("recognition", 0.9),
        ("qr code", 1.0), ("inspection", 0.8), ("defect", 0.8),
    ],
    BusinessCategory.SUPPLY_CHAIN: [
        ("supplier", 1.0), ("procurement", 1.0), ("purchase order", 1.0),
        ("lead time", 1.0), ("sourcing", 1.0), ("vendor", 1.0),
        ("delivery", 0.9), ("shipment", 0.9), ("logistics", 1.0),
        ("supply chain", 1.0), ("transfer", 0.8), ("warehouse transfer", 1.0),
        ("reduce procurement cost", 1.0), ("procurement cost", 1.0),
        ("inbound", 0.8), ("outbound", 0.8), ("distribution", 0.9),
    ],
    BusinessCategory.PROMOTION: [
        ("promotion", 1.0), ("discount", 1.0), ("campaign", 1.0),
        ("marketing", 1.0), ("sale event", 1.0), ("flash sale", 1.0),
        ("clearance sale", 1.0), ("bundle", 0.9), ("offer", 0.8),
        ("coupon", 0.9), ("pricing strategy", 0.9), ("upsell", 0.9),
        ("cross sell", 0.9), ("loyalty", 0.8), ("target audience", 0.8),
    ],
    BusinessCategory.IOT: [
        ("sensor", 1.0), ("temperature", 0.9), ("mqtt", 1.0),
        ("threshold", 0.8), ("telemetry", 1.0), ("iot", 1.0),
        ("humidity", 0.9), ("alert", 0.7), ("monitoring", 0.8),
        ("real-time", 0.7), ("device", 0.8), ("hardware", 0.8),
        ("rack sensor", 0.9), ("cold chain", 1.0), ("freezer", 0.9),
    ],
    BusinessCategory.SECURITY: [
        ("security", 1.0), ("access control", 1.0), ("authentication", 1.0),
        ("unauthorized", 1.0), ("breach", 1.0), ("audit", 0.9),
        ("compliance", 0.9), ("permission", 0.8), ("role", 0.7),
        ("fraud", 1.0), ("theft", 1.0), ("loss prevention", 1.0),
        ("surveillance", 1.0), ("incident", 0.8), ("vulnerability", 0.9),
    ],
    BusinessCategory.BUSINESS_INTELLIGENCE: [
        ("report", 1.0), ("dashboard", 1.0), ("kpi", 1.0),
        ("analytics", 1.0), ("insight", 0.9), ("trend", 0.8),
        ("metric", 0.9), ("performance", 0.8), ("benchmark", 0.9),
        ("board meeting", 1.0), ("presentation", 0.8), ("forecast report", 0.9),
        ("data analysis", 1.0), ("business review", 0.9), ("monthly report", 1.0),
        ("prepare", 0.6), ("summary", 0.7), ("executive summary", 1.0),
    ],
}

# ---------------------------------------------------------------------------
# Priority Keywords
# ---------------------------------------------------------------------------

PRIORITY_KEYWORDS = {
    BusinessPriority.CRITICAL: [
        "urgent", "critical", "emergency", "immediate", "crisis",
        "asap", "outage", "failure", "breach", "compliance violation",
    ],
    BusinessPriority.HIGH: [
        "important", "high priority", "escalate", "soon", "today",
        "board", "executive", "deadline", "expiry", "increase profit",
    ],
    BusinessPriority.LOW: [
        "low priority", "when possible", "eventually", "minor", "nice to have",
        "optional", "future", "long term",
    ],
}

# ---------------------------------------------------------------------------
# Business metadata templates per (category, goal_type)
# ---------------------------------------------------------------------------

_BUSINESS_METADATA: Dict[str, Dict[str, Any]] = {
    # inventory goals
    "reduce expiry": {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 4.0,
        "risk_level": RiskLevel.HIGH,
        "expected_outcome": "Reduce write-offs by separating expired stock, prioritizing the earliest sellable expiry dates, and reviewing eligible stock for markdowns.",
    },
    "transfer inventory": {
        "business_value": BusinessValue.MEDIUM,
        "urgency_hours": 12.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Balance stock across warehouse locations to improve availability.",
    },
    "optimize warehouse": {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 48.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Improve warehouse layout efficiency and reduce pick times.",
    },
    # finance goals
    "increase profit": {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 8.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Identify margin improvement opportunities across categories.",
    },
    "reduce procurement cost": {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 24.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Negotiate better supplier terms or consolidate orders to reduce COGS by 10%+.",
    },
    "prepare board meeting": {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 6.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Produce comprehensive BI report with KPIs, trends, and executive recommendations.",
    },
    # defaults per category
    BusinessCategory.INVENTORY: {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 24.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Improve inventory accuracy and reduce waste.",
    },
    BusinessCategory.FINANCE: {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 8.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Improve financial performance and reduce costs.",
    },
    BusinessCategory.VISION: {
        "business_value": BusinessValue.MEDIUM,
        "urgency_hours": 24.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Improve visual inspection accuracy and processing speed.",
    },
    BusinessCategory.SUPPLY_CHAIN: {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 24.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Improve supply chain efficiency and reduce lead times.",
    },
    BusinessCategory.PROMOTION: {
        "business_value": BusinessValue.MEDIUM,
        "urgency_hours": 48.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Increase sales velocity and reduce slow-moving inventory.",
    },
    BusinessCategory.IOT: {
        "business_value": BusinessValue.MEDIUM,
        "urgency_hours": 2.0,
        "risk_level": RiskLevel.HIGH,
        "expected_outcome": "Prevent product loss from environmental condition failures.",
    },
    BusinessCategory.SECURITY: {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 1.0,
        "risk_level": RiskLevel.HIGH,
        "expected_outcome": "Close security vulnerabilities and strengthen access controls.",
    },
    BusinessCategory.BUSINESS_INTELLIGENCE: {
        "business_value": BusinessValue.MEDIUM,
        "urgency_hours": 6.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Provide actionable business insights to decision makers.",
    },
    BusinessCategory.MULTI_DOMAIN: {
        "business_value": BusinessValue.HIGH,
        "urgency_hours": 12.0,
        "risk_level": RiskLevel.MEDIUM,
        "expected_outcome": "Address multiple business areas simultaneously.",
    },
    BusinessCategory.UNKNOWN: {
        "business_value": BusinessValue.LOW,
        "urgency_hours": 48.0,
        "risk_level": RiskLevel.LOW,
        "expected_outcome": "Analyse goal and determine appropriate course of action.",
    },
}


class EnhancedGoalClassifier:
    """
    Enhanced keyword-based classifier for Sprint 2.
    Produces category, priority, business_value, urgency_hours,
    risk_level, and expected_outcome for each goal.
    """

    @staticmethod
    def classify(goal_text: str) -> Dict[str, Any]:
        """
        Classify a goal and return full business metadata.

        Returns:
            dict with keys: category, priority, confidence, business_value,
                            urgency_hours, risk_level, expected_outcome
        """
        text = goal_text.lower().strip()

        # 1. Category scoring
        scores: Dict[str, float] = {}
        for cat, keywords in CATEGORY_KEYWORDS.items():
            score = 0.0
            for kw, weight in keywords:
                if kw in text:
                    score += weight
            if score > 0:
                scores[cat] = score

        # Determine category
        if not scores:
            category = BusinessCategory.UNKNOWN
            confidence = 0.0
        else:
            sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_score = sorted_cats[0][1]
            # multi-domain if second score is within 60% of top
            if len(sorted_cats) >= 2 and sorted_cats[1][1] >= top_score * 0.6:
                category = BusinessCategory.MULTI_DOMAIN
            else:
                category = sorted_cats[0][0]
            max_possible = 5.0
            confidence = min(0.99, top_score / max_possible)

        # 2. Priority scoring
        priority = BusinessPriority.MEDIUM  # default
        for prio, keywords in PRIORITY_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                priority = prio
                break  # highest priority match wins (dict ordered critical first)

        # 3. Business metadata — check specific goal phrases first, then category default
        meta = _BUSINESS_METADATA.get(BusinessCategory.UNKNOWN)  # fallback
        for phrase, data in _BUSINESS_METADATA.items():
            if phrase.startswith("eb_") or phrase in BusinessCategory.__dict__.values():
                continue
            if phrase in text:
                meta = data
                break
        else:
            meta = _BUSINESS_METADATA.get(category, _BUSINESS_METADATA[BusinessCategory.UNKNOWN])

        return {
            "category": category,
            "priority": priority,
            "confidence": round(confidence, 4),
            "business_value": meta["business_value"],
            "urgency_hours": meta["urgency_hours"],
            "risk_level": meta["risk_level"],
            "expected_outcome": meta["expected_outcome"],
        }
