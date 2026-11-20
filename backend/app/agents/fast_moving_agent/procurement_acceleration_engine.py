class ProcurementAccelerationEngine:
    """
    Generates accelerated procurement recommendations.
    """

    @staticmethod
    def get_procurement_priority(growth_classification: str, stockout_risk: str) -> str:
        """
        NORMAL -> STANDARD
        WATCHLIST -> STANDARD
        FAST MOVING -> PRIORITY
        HIGH GROWTH -> PRIORITY
        EXPLOSIVE DEMAND -> EMERGENCY
        
        Also elevates to EMERGENCY if stockout_risk is EMERGENCY.
        """
        if growth_classification == "EXPLOSIVE DEMAND" or stockout_risk == "EMERGENCY":
            return "EMERGENCY"
        elif growth_classification in ["HIGH GROWTH", "FAST MOVING"] or stockout_risk == "CRITICAL":
            return "PRIORITY"
        else:
            return "STANDARD"
