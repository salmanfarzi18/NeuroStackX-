class PromotionScoreEngine:
    @staticmethod
    def calculate_score(campaign_type: str, expiry_days: int = None, is_slow_moving: bool = False) -> float:
        """
        Calculate Expected Success Probability (0-100) based on campaign type and urgency.
        """
        base_score = 50.0

        if campaign_type == "CLEARANCE":
            base_score = 90.0
        elif campaign_type == "FLASH_SALE":
            base_score = 85.0
        elif campaign_type == "BUY_X_GET_Y":
            base_score = 75.0
        elif campaign_type == "BUNDLE":
            base_score = 70.0
        elif campaign_type == "DISCOUNT":
            base_score = 65.0
        elif campaign_type == "COMBO_PACK":
            base_score = 60.0

        if expiry_days is not None:
            if expiry_days <= 5:
                base_score += 5.0

        if is_slow_moving:
            base_score -= 5.0 # Slower items have slightly lower guaranteed success

        return min(100.0, max(0.0, base_score))
