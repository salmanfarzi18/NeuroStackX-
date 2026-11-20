import logging

logger = logging.getLogger("confidence_engine")

class ConfidenceEngine:
    """Evaluates the confidence score, risk level, and reliability of predictions."""

    @classmethod
    def calculate_confidence(cls, data_points_count: int, variance: float = 0.0) -> tuple[float, str, str]:
        """
        Calculates confidence score (0-100%), risk level (Low, Medium, High, Critical), 
        and reliability description based on data volume and variance.
        """
        # Baseline score depends on data points count (historical data depth)
        if data_points_count == 0:
            return 0.0, "Critical", "No historical data available. Insufficient data quality."
        
        # 1-5 samples: very low
        if data_points_count < 5:
            base_score = 40.0
            reliability = "Low Data Depth. Suggests high margin of error."
        # 5-20 samples: moderate
        elif data_points_count < 20:
            base_score = 75.0
            reliability = "Moderate Data Volume. Reliable for general trends."
        # 20+ samples: high
        else:
            base_score = 92.0
            reliability = "High Data Volume. Strong historical evidence."

        # Penalty for high variance (if variance > 0.5)
        variance_penalty = min(20.0, variance * 10.0)
        confidence = max(10.0, min(100.0, base_score - variance_penalty))

        # Map confidence to risk level
        if confidence >= 85.0:
            risk_level = "Low"
        elif confidence >= 65.0:
            risk_level = "Medium"
        elif confidence >= 40.0:
            risk_level = "High"
        else:
            risk_level = "Critical"

        return round(confidence, 1), risk_level, reliability
