class ExecutivePriorityEngine:
    def determine_priority(self, exec_score: float, risk_level: str, demand_forecast: int, current_stock: int) -> str:
        """
        Assign priority: Critical, High, Medium, Low
        Rules:
        Critical: Stock-Out Risk (High/Critical) + High Demand or Exec Score > 80
        High: Forecast Growth > 30% or Medium Risk with low stock
        Medium: Inventory Adjustment Needed
        Low: Minor Optimization
        """
        # Simplistic mapping based on specs
        if risk_level == "Critical" or (risk_level == "High" and demand_forecast > current_stock * 1.5):
            return "Critical"
        
        if demand_forecast > current_stock * 1.3 or exec_score >= 70:
            return "High"
            
        if exec_score >= 40:
            return "Medium"
            
        return "Low"
