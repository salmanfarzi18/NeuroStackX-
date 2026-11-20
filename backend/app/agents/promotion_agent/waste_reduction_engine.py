class WasteReductionEngine:
    @staticmethod
    def calculate_reduction(campaign_type: str) -> float:
        """
        Calculates Expected Waste Reduction %.
        Example: Current Waste Risk = 100 Units, After Promotion = 20 Units. Reduction = 80%.
        """
        reduction_rate = 0.0

        if campaign_type == "CLEARANCE":
            reduction_rate = 0.90 # 90% waste reduction
        elif campaign_type == "FLASH_SALE":
            reduction_rate = 0.85
        elif campaign_type == "BUY_X_GET_Y":
            reduction_rate = 0.75
        elif campaign_type == "BUNDLE":
            reduction_rate = 0.70
        elif campaign_type == "DISCOUNT":
            reduction_rate = 0.60
        elif campaign_type == "COMBO_PACK":
            reduction_rate = 0.65

        return reduction_rate * 100.0
