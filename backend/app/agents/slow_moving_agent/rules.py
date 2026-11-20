class SlowMovingRules:
    @staticmethod
    def is_slow_moving(sales_30d: int, current_stock: int) -> bool:
        """A product is slow moving if sales are < 5 in 30 days and stock > 15."""
        return sales_30d < 5 and current_stock > 15

    @staticmethod
    def is_dead_stock(sales_30d: int, current_stock: int) -> bool:
        """Dead stock: zero sales in 30 days and stock > 10."""
        return sales_30d == 0 and current_stock > 10

    @staticmethod
    def suggest_promotion(current_stock: int, sales_30d: int, product_name: str) -> list:
        """Generates promotion suggestions based on velocity and stock."""
        suggestions = []
        
        if SlowMovingRules.is_dead_stock(sales_30d, current_stock):
            suggestions.append({
                "type": "clearance",
                "text": f"Launch clearance sale for {product_name}. Mark down 40% to liquidate {current_stock} units of dead stock.",
                "expected_reduction": int(current_stock * 0.6)
            })
            suggestions.append({
                "type": "bundle",
                "text": f"Bundle {product_name} with a fast-moving product at 15% combined discount.",
                "expected_reduction": int(current_stock * 0.3)
            })
        elif SlowMovingRules.is_slow_moving(sales_30d, current_stock):
            weeks_to_clear = int(current_stock / max(1, sales_30d / 4))
            suggestions.append({
                "type": "discount",
                "text": f"Apply 20% discount on {product_name}. At current velocity, stock will take ~{weeks_to_clear} weeks to clear.",
                "expected_reduction": int(current_stock * 0.25)
            })
            suggestions.append({
                "type": "flash_sale",
                "text": f"Run a 7-day flash sale for {product_name} to stimulate demand and reduce holding costs.",
                "expected_reduction": int(current_stock * 0.15)
            })

        return suggestions
