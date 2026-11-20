import random

class ExecutiveSimulationEngine:
    def simulate_scenarios(self, product_id: int, recommended_qty: int, unit_price: float) -> list:
        """
        Simulates alternative decision scenarios:
        - Scenario A: Conservative (-50% order qty)
        - Scenario B: Recommended (Baseline)
        - Scenario C: Aggressive (+50% order qty)
        """
        if recommended_qty <= 0:
            return []
            
        scenarios = []
        
        # Base expected revenue (dummy calculation)
        base_revenue = recommended_qty * unit_price * 1.5
        base_cost = recommended_qty * unit_price
        
        # Scenario A: Conservative
        qty_a = int(recommended_qty * 0.5)
        scenarios.append({
            "product_id": product_id,
            "scenario_name": "Conservative",
            "expected_revenue": base_revenue * 0.6,
            "expected_cost": qty_a * unit_price,
            "risk_level": "High", # Higher stockout risk
            "inventory_health": 60.0,
            "recommendation": f"Order {qty_a} units. Higher risk of stockouts but lower capital tie-up."
        })
        
        # Scenario B: Recommended
        scenarios.append({
            "product_id": product_id,
            "scenario_name": "Recommended",
            "expected_revenue": base_revenue,
            "expected_cost": base_cost,
            "risk_level": "Low",
            "inventory_health": 95.0,
            "recommendation": f"Order {recommended_qty} units. Best balance of risk and reward."
        })
        
        # Scenario C: Aggressive
        qty_c = int(recommended_qty * 1.5)
        scenarios.append({
            "product_id": product_id,
            "scenario_name": "Aggressive",
            "expected_revenue": base_revenue * 1.1, # Diminishing returns
            "expected_cost": qty_c * unit_price,
            "risk_level": "Medium", # Overstock risk
            "inventory_health": 80.0,
            "recommendation": f"Order {qty_c} units. Prevents stockouts but risks overstock and ties up capital."
        })
        
        return scenarios
