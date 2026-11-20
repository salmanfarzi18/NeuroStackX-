class StockoutEngine:
    """
    Predicts when inventory will reach zero.
    Formula: Days Until Stock-Out = Current Stock / Daily Sales Velocity
    """

    @staticmethod
    def predict_days_until_stockout(current_stock: int, daily_velocity: float) -> int:
        if daily_velocity <= 0:
            return 999 # Safe, essentially infinite days
        return int(current_stock / daily_velocity)

    @staticmethod
    def classify_risk(days: int) -> str:
        """
        Days > 30 -> LOW
        15-30 Days -> MEDIUM
        7-14 Days -> HIGH
        3-6 Days -> CRITICAL
        0-2 Days -> EMERGENCY
        """
        if days > 30:
            return "LOW"
        elif days >= 15:
            return "MEDIUM"
        elif days >= 7:
            return "HIGH"
        elif days >= 3:
            return "CRITICAL"
        else:
            return "EMERGENCY"
