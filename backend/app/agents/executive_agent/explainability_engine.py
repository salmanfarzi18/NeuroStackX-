from typing import List, Dict, Any

class ExecutiveExplainabilityEngine:
    def generate_reasoning(self, final_decision: str, agent_findings: List[Dict[str, Any]], conflicts: list) -> str:
        """
        Generates structured reasoning for the decision by aggregating agent reasons.
        """
        reasons = []
        
        for finding in agent_findings:
            agent = finding.get("agent_name")
            reason = finding.get("reason")
            
            if reason:
                if agent == "demand_agent":
                    reasons.append(f"Demand Forecast: {reason}")
                elif agent == "inventory_agent":
                    reasons.append(f"Inventory Health: {reason}")
                elif agent == "cost_agent":
                    reasons.append(f"Financial: {reason}")
                elif agent == "risk_agent":
                    reasons.append(f"Risk Alert: {reason}")
                elif agent == "expiry_agent":
                    reasons.append(f"Expiry Warning: {reason}")
                elif agent == "promotion_agent":
                    reasons.append(f"Promotion: {reason}")
                else:
                    reasons.append(f"{agent}: {reason}")
                    
        if conflicts:
            reasons.append(f"Resolved {len(conflicts)} inter-agent conflicts.")
            
        return " | ".join(reasons) if reasons else "Based on standard operational baseline."
