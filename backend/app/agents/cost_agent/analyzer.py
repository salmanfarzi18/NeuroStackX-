from app.agents.cost_agent.rules import CostRules

class CostAnalyzer:
    @staticmethod
    def analyze(unit_price: float, order_quantity: int, supplier_name: str, product_id: int = 1) -> dict:
        """Runs full cost analysis for a product procurement."""
        alternate_price = CostRules.generate_alternate_price(unit_price, product_id)
        comparison = CostRules.compare_suppliers(unit_price, alternate_price)

        if comparison["best"] == "alternate":
            selected_price = alternate_price
            selected_supplier = f"Alternate ({supplier_name} competitor)"
            savings = round(comparison["savings_per_unit"] * order_quantity, 2)
        else:
            selected_price = unit_price
            selected_supplier = supplier_name
            savings = 0.0

        procurement_cost = CostRules.calculate_procurement_cost(selected_price, order_quantity)
        budget_status = CostRules.evaluate_budget_status(procurement_cost)

        return {
            "selected_supplier": selected_supplier,
            "procurement_cost": procurement_cost,
            "estimated_savings": savings,
            "budget_status": budget_status,
            "primary_price": unit_price,
            "alternate_price": alternate_price
        }
