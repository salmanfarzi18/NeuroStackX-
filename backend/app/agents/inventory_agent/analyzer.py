from app.agents.inventory_agent.rules import InventoryRules

class InventoryAnalyzer:
    @staticmethod
    def analyze(current_stock: int, forecast_7d: int, forecast_30d: int, velocity: str) -> dict:
        safety_stock = InventoryRules.calculate_safety_stock(forecast_7d, velocity)
        reorder_point = InventoryRules.calculate_reorder_point(safety_stock, forecast_7d)
        order_quantity = InventoryRules.calculate_order_quantity(current_stock, reorder_point, forecast_30d, safety_stock)
        health_score = InventoryRules.calculate_health_score(current_stock, safety_stock)
        
        return {
            "safety_stock": safety_stock,
            "reorder_point": reorder_point,
            "recommended_order_quantity": order_quantity,
            "inventory_health_score": health_score
        }
