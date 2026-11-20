class RevenueRecoveryEngine:
    @staticmethod
    def calculate_recovery(campaign_type: str, price: float, quantity: int) -> float:
        """
        Calculate Potential Revenue Recovery.
        Example: Loss = 1000, Recovery = 700.
        """
        total_value = price * quantity
        recovery_rate = 0.0

        if campaign_type == "CLEARANCE":
            recovery_rate = 0.50 # 50% recovery
        elif campaign_type == "FLASH_SALE":
            recovery_rate = 0.70 # 70% recovery
        elif campaign_type == "BUY_X_GET_Y":
            recovery_rate = 0.66 # Roughly 66% if buy 2 get 1
        elif campaign_type == "BUNDLE":
            recovery_rate = 0.80
        elif campaign_type == "DISCOUNT":
            recovery_rate = 0.80 # 20% discount
        elif campaign_type == "COMBO_PACK":
            recovery_rate = 0.85

        return total_value * recovery_rate
