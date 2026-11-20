class ExecutiveScoringEngine:
    def __init__(self):
        # Weights defined by business rules
        self.weights = {
            "demand": 0.35,
            "inventory": 0.25,
            "cost": 0.20,
            "risk": 0.15,
            "promotion": 0.05
        }

    def calculate_score(self, demand_score: float, inv_health: float, cost_score: float, risk_score: float, promo_score: float) -> tuple[float, float]:
        """
        Calculates the overall Executive Decision Score and Confidence.
        Inputs should be 0-100 normalized scores.
        Returns: (executive_score, confidence_score)
        """
        # Ensure values are within 0-100
        d_s = max(0.0, min(100.0, demand_score))
        i_s = max(0.0, min(100.0, inv_health))
        c_s = max(0.0, min(100.0, cost_score))
        r_s = max(0.0, min(100.0, risk_score)) # Here lower risk might mean higher score, assumes it's normalized to "benefit" or risk impact handled
        p_s = max(0.0, min(100.0, promo_score))

        exec_score = (
            (d_s * self.weights["demand"]) +
            (i_s * self.weights["inventory"]) +
            (c_s * self.weights["cost"]) +
            (r_s * self.weights["risk"]) +
            (p_s * self.weights["promotion"])
        )

        # Basic confidence calculation based on data availability (assuming all available is 1.0)
        # We can simulate confidence drops if a score is extremely low or missing, but for now we keep it high.
        confidence = 0.95 
        if exec_score < 40:
            confidence -= 0.1
        if r_s > 80: # If risk score is high impact
            confidence -= 0.05

        return round(exec_score, 2), max(0.0, min(1.0, round(confidence, 2)))
