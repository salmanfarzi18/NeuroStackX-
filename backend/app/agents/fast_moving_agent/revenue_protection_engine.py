class RevenueProtectionEngine:
    """
    Estimates revenue loss if stock-out occurs.
    Formula: Forecast Demand * Product Price
    """

    @staticmethod
    def estimate_lost_revenue(forecasted_demand: int, product_price: float) -> float:
        return round(forecasted_demand * product_price, 2)
