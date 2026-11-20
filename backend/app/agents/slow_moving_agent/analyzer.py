from app.agents.slow_moving_agent.rules import SlowMovingRules

class SlowMovingAnalyzer:
    @staticmethod
    def analyze(current_stock: int, sales_30d: int, product_name: str) -> list:
        """Analyzes a product for slow-moving and dead-stock status and returns suggestions."""
        return SlowMovingRules.suggest_promotion(current_stock, sales_30d, product_name)
