class GrowthEngine:
    """
    Detects products with rapidly increasing demand.
    Formula: ((Current Period Sales - Previous Period Sales) / Previous Period Sales) * 100
    """

    @staticmethod
    def calculate_growth_percentage(current_sales: int, previous_sales: int) -> float:
        if previous_sales == 0:
            if current_sales > 0:
                return 100.0 # Arbitrary cap for infinite growth when previous was 0
            return 0.0
            
        growth = ((current_sales - previous_sales) / previous_sales) * 100.0
        return round(growth, 2)

    @staticmethod
    def classify_growth(growth_percentage: float) -> str:
        """
        Growth < 10% -> NORMAL
        10-30% -> WATCHLIST
        30-60% -> FAST MOVING
        60-100% -> HIGH GROWTH
        100%+ -> EXPLOSIVE DEMAND
        """
        if growth_percentage >= 100:
            return "EXPLOSIVE DEMAND"
        elif growth_percentage >= 60:
            return "HIGH GROWTH"
        elif growth_percentage >= 30:
            return "FAST MOVING"
        elif growth_percentage >= 10:
            return "WATCHLIST"
        else:
            return "NORMAL"
