class CostRules:
    @staticmethod
    def compare_suppliers(primary_price: float, alternate_price: float) -> dict:
        """Compares two supplier prices and calculates savings."""
        if alternate_price < primary_price:
            savings_per_unit = primary_price - alternate_price
            best = "alternate"
        else:
            savings_per_unit = 0.0
            best = "primary"
        return {"best": best, "savings_per_unit": savings_per_unit}

    @staticmethod
    def calculate_procurement_cost(unit_price: float, order_quantity: int) -> float:
        """Total procurement cost for an order."""
        return round(unit_price * order_quantity, 2)

    @staticmethod
    def evaluate_budget_status(procurement_cost: float, avg_monthly_budget: float = 5000.0) -> str:
        """Evaluates the budget impact of a procurement."""
        if procurement_cost <= avg_monthly_budget * 0.5:
            return "Well Within Budget"
        elif procurement_cost <= avg_monthly_budget:
            return "Within Budget"
        elif procurement_cost <= avg_monthly_budget * 1.5:
            return "Over Budget"
        else:
            return "Significantly Over Budget"

    @staticmethod
    def generate_alternate_price(primary_price: float, product_id: int = 1) -> float:
        """Simulates an alternate supplier price deterministically based on product ID (10-25% higher or lower)."""
        import hashlib
        # Create a deterministic float between 0.80 and 1.25 based on product_id
        hash_val = int(hashlib.md5(str(product_id).encode()).hexdigest()[:8], 16)
        # Map 0 - 0xFFFFFFFF to 0.80 - 1.25
        normalized = hash_val / 0xFFFFFFFF
        factor = 0.80 + (normalized * 0.45)
        return round(primary_price * factor, 2)
