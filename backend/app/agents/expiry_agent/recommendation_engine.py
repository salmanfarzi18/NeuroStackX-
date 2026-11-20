from typing import Tuple

def determine_priority_level(risk_level: str) -> str:
    """
    EMERGENCY -> P1
    CRITICAL -> P2
    HIGH -> P3
    MEDIUM -> P4
    LOW -> P4
    EXPIRED -> P1
    """
    mapping = {
        "EMERGENCY": "P1",
        "CRITICAL": "P2",
        "HIGH": "P3",
        "MEDIUM": "P4",
        "LOW": "P4",
        "EXPIRED": "P1"
    }
    return mapping.get(risk_level, "P4")

def generate_recommendation(risk_level: str) -> Tuple[str, str]:
    """
    Returns a tuple of (Recommendation Text, Action Required)
    """
    if risk_level == "LOW":
        return "Continue Monitoring", "MONITOR"
    elif risk_level == "MEDIUM":
        return "Increase Product Visibility", "PROMOTE"
    elif risk_level == "HIGH":
        return "Prepare Promotion Campaign", "PROMOTE"
    elif risk_level == "CRITICAL":
        return "Apply Immediate Discount", "DISCOUNT"
    elif risk_level == "EMERGENCY":
        return "Flash Sale Recommended", "CLEARANCE"
    elif risk_level == "EXPIRED":
        return "Remove Inventory", "REMOVE"
    return "Continue Monitoring", "MONITOR"
