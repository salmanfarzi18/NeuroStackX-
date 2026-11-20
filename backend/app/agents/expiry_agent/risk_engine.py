from datetime import datetime

def calculate_days_remaining(expiry_date: datetime, current_date: datetime) -> int:
    delta = expiry_date - current_date
    return delta.days

def calculate_risk_score(days_remaining: int) -> float:
    # 100 - Days Remaining, Clamped 0-100
    score = 100 - days_remaining
    return max(0.0, min(100.0, float(score)))

def determine_risk_level(days_remaining: int) -> str:
    if days_remaining < 0:
        return "EXPIRED"
    elif days_remaining <= 6:
        return "EMERGENCY"
    elif days_remaining <= 14:
        return "CRITICAL"
    elif days_remaining <= 29:
        return "HIGH"
    elif days_remaining <= 59:
        return "MEDIUM"
    else:
        return "LOW"
