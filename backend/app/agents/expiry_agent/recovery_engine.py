def calculate_expected_recovery(estimated_loss: float, risk_level: str) -> float:
    """
    Estimate potential revenue recovery if product is promoted before expiry.
    Different risk levels imply different discounts, hence different recovery values.
    """
    if risk_level == "LOW":
        return estimated_loss  # No discount needed yet
    elif risk_level == "MEDIUM":
        return estimated_loss * 0.90  # 10% discount
    elif risk_level == "HIGH":
        return estimated_loss * 0.75  # 25% discount
    elif risk_level == "CRITICAL":
        return estimated_loss * 0.50  # 50% discount
    elif risk_level == "EMERGENCY":
        return estimated_loss * 0.25  # 75% discount
    else: # EXPIRED
        return 0.0 # 100% loss
