class InventoryRules:
    @staticmethod
    def calculate_safety_stock(forecast_7d: int, velocity: str) -> int:
        """Calculates recommended safety stock based on product velocity."""
        if velocity == "Fast Moving":
            return int(round(forecast_7d * 1.5))
        elif velocity == "Slow Moving":
            return int(round(forecast_7d * 1.0))
        else: # Medium Moving
            return int(round(forecast_7d * 1.2))

    @staticmethod
    def calculate_reorder_point(safety_stock: int, forecast_7d: int) -> int:
        """Calculates reorder point."""
        return safety_stock + forecast_7d

    @staticmethod
    def calculate_order_quantity(current_stock: int, reorder_point: int, forecast_30d: int, safety_stock: int) -> int:
        """Calculates recommended order quantity to replenish inventory."""
        if current_stock < reorder_point:
            quantity = (forecast_30d + safety_stock) - current_stock
            return max(50, int(round(quantity)))
        return 0

    @staticmethod
    def calculate_health_score(current_stock: int, safety_stock: int) -> float:
        """Calculates inventory health score (0 to 100%)."""
        if safety_stock <= 0:
            return 100.0
            
        if current_stock == 0:
            return 0.0
        elif current_stock < safety_stock:
            return float(round((current_stock / safety_stock) * 100, 2))
        elif current_stock > safety_stock * 2.5:
            overstock_ratio = current_stock / (safety_stock * 2.5)
            score = 100.0 - (overstock_ratio - 1.0) * 20.0
            return float(round(max(40.0, score), 2))
        else:
            return 100.0
