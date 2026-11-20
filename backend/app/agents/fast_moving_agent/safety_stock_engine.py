class SafetyStockEngine:
    """
    Increases safety stock dynamically based on demand spikes.
    """

    @staticmethod
    def calculate_new_safety_stock(current_safety_stock: int, growth_classification: str) -> int:
        """
        Dynamically adjusts safety stock.
        EXPLOSIVE DEMAND -> 3x
        HIGH GROWTH -> 2x
        FAST MOVING -> 1.5x
        WATCHLIST -> 1.2x
        NORMAL -> 1x
        """
        multipliers = {
            "EXPLOSIVE DEMAND": 3.0,
            "HIGH GROWTH": 2.0,
            "FAST MOVING": 1.5,
            "WATCHLIST": 1.2,
            "NORMAL": 1.0
        }
        
        multiplier = multipliers.get(growth_classification, 1.0)
        
        # Ensure we have at least 10 baseline if it's currently 0
        base_stock = current_safety_stock if current_safety_stock > 0 else 10
        
        return int(base_stock * multiplier)
