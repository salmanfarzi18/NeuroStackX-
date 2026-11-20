from typing import List, Dict, Any

class ExecutiveConflictResolver:
    def __init__(self):
        # Priority Hierarchy: Risk > Demand > Inventory > Cost > Promotion
        self.hierarchy = ["risk_agent", "demand_agent", "inventory_agent", "cost_agent", "promotion_agent"]

    def detect_and_resolve(self, agent_findings: List[Dict[str, Any]]) -> list:
        """
        Detect conflicts between agent recommendations and resolve them based on the hierarchy.
        Returns a list of resolved conflicts.
        """
        conflicts = []
        
        inventory_finding = next((f for f in agent_findings if f["agent_name"] == "inventory_agent"), None)
        cost_finding = next((f for f in agent_findings if f["agent_name"] == "cost_agent"), None)
        demand_finding = next((f for f in agent_findings if f["agent_name"] == "demand_agent"), None)
        risk_findings = [f for f in agent_findings if f["agent_name"] == "risk_agent"]
        
        # Conflict 1: Inventory wants to procure, but there is a High Risk
        if inventory_finding and inventory_finding["decision_type"] == "procure":
            qty = inventory_finding["evidence"].get("recommended_qty", 0)
            if qty > 0:
                for risk in risk_findings:
                    risk_level = risk["evidence"].get("level", "Low")
                    if risk_level in ["High", "Critical"]:
                        conflicts.append({
                            "conflict_type": f"Risk vs Procurement",
                            "agents_involved": "risk_agent, inventory_agent",
                            "conflict_description": f"Inventory recommends ordering {qty}, but Risk Agent reports {risk_level} risk ({risk['decision']}).",
                            "resolution": "Risk priority overrides Procurement. Reduce order quantity or mitigate risk.",
                            "resolution_confidence": 0.90
                        })
                        
        # Conflict 2: Inventory wants to procure, but Cost says Over Budget
        if inventory_finding and cost_finding:
            qty = inventory_finding["evidence"].get("recommended_qty", 0)
            budget_status = cost_finding["evidence"].get("budget", "Within Budget")
            
            if qty > 0 and budget_status != "Within Budget":
                # Check demand
                high_demand = False
                if demand_finding:
                    forecast = demand_finding["evidence"].get("forecast_30_day", 0)
                    current_stock = inventory_finding["evidence"].get("current_stock", 0)
                    if forecast > (current_stock * 2):
                        high_demand = True
                        
                if high_demand:
                    conflicts.append({
                        "conflict_type": "Budget vs High Demand",
                        "agents_involved": "cost_agent, inventory_agent, demand_agent",
                        "conflict_description": f"Budget is {budget_status}, but Demand is critically high.",
                        "resolution": "Demand priority overrides Cost. Approve budget exception.",
                        "resolution_confidence": 0.85
                    })
                else:
                    conflicts.append({
                        "conflict_type": "Budget Constraint",
                        "agents_involved": "cost_agent, inventory_agent",
                        "conflict_description": f"Cost Agent reports {budget_status} for {qty} units.",
                        "resolution": "Cost priority applied. Reduce order quantity by 50%.",
                        "resolution_confidence": 0.88
                    })
                    
        return conflicts
