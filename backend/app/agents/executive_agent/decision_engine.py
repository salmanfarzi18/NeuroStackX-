from typing import Dict, Any, List
from .scoring_engine import ExecutiveScoringEngine
from .priority_engine import ExecutivePriorityEngine
from .conflict_resolver import ExecutiveConflictResolver
from .explainability_engine import ExecutiveExplainabilityEngine
from .simulation_engine import ExecutiveSimulationEngine
from .knowledge_base import ExecutiveKnowledgeBase
import json

class ExecutiveDecisionEngine:
    def __init__(self):
        self.scoring = ExecutiveScoringEngine()
        self.priority = ExecutivePriorityEngine()
        self.conflict = ExecutiveConflictResolver()
        self.explainability = ExecutiveExplainabilityEngine()
        self.simulation = ExecutiveSimulationEngine()
        self.knowledge = ExecutiveKnowledgeBase()

    def process_product(self, product_id: int, product_price: float, agent_findings: List[Dict[str, Any]],
                        twin_health: float = 100.0, rack_health: float = 100.0, zone_health: float = 100.0, util_trends: str = "Stable", opt_suggs: list = None, twin_events: list = None, eff_score: float = 100.0) -> Dict[str, Any]:
        """
        Orchestrates all executive intelligence engines to generate a final decision with Digital Twin insights.
        Uses standardized AgentFinding inputs.
        """
        # 1. Resolve Conflicts dynamically based on AgentFindings
        conflicts = self.conflict.detect_and_resolve(agent_findings)
        
        # 2. Extract Base Scores
        # We will parse the AgentFindings list to find the components
        demand_score = 50.0
        inv_score = 50.0
        cost_score = 40.0
        risk_score_input = 100.0
        promo_score = 50.0
        
        demand_forecast = 0
        current_stock = 0
        highest_risk_level = "Low"
        recommended_qty = 0
        
        for finding in agent_findings:
            agent = finding.get("agent_name")
            evidence = finding.get("evidence", {})
            confidence = finding.get("confidence", 0.5)
            
            if agent == "demand_agent":
                demand_score = confidence * 100
                demand_forecast = evidence.get("forecast_30_day", 0)
            elif agent == "inventory_agent":
                inv_score = evidence.get("health", 50.0)
                current_stock = evidence.get("current_stock", 0)
                recommended_qty = evidence.get("recommended_qty", 0)
            elif agent == "cost_agent":
                cost_score = 100.0 if evidence.get("budget") == "Within Budget" else 40.0
            elif agent == "risk_agent":
                # High risk -> lower score input to drop overall executive score
                risk = evidence.get("score", 0)
                if (100.0 - (risk * 100.0)) < risk_score_input:
                    risk_score_input = 100.0 - (risk * 100.0)
                r_level = finding.get("priority", "Low")
                if r_level in ["Critical", "High"] and highest_risk_level != "Critical":
                    highest_risk_level = r_level
            elif agent == "promotion_agent":
                promo_score = confidence * 100

        # 3. Calculate Executive Score
        exec_score, confidence = self.scoring.calculate_score(demand_score, inv_score, cost_score, risk_score_input, promo_score)
        
        # 4. Determine Priority
        priority = self.priority.determine_priority(exec_score, highest_risk_level, demand_forecast, current_stock)
        
        # 5. Generate Final Decision Text
        decision_type = "monitor"
        final_decision = "Monitor stock levels. No immediate action required."
        
        final_qty = recommended_qty
        
        # Apply conflict resolutions
        for c in conflicts:
            if "Reduce order" in c["resolution"]:
                final_qty = int(final_qty * 0.5)
            if "Risk priority" in c["resolution"]:
                priority = "Critical"

        # Priority resolution
        expiry_finding = next((f for f in agent_findings if f["agent_name"] == "expiry_agent"), None)
        promo_finding = next((f for f in agent_findings if f["agent_name"] == "promotion_agent"), None)
        
        if expiry_finding and expiry_finding["risk_level"] in ["CRITICAL", "EMERGENCY", "EXPIRED"]:
            decision_type = "expiry_action"
            final_decision = f"Expiry Alert: {expiry_finding['decision']}. Action Required: {expiry_finding['recommended_action']}."
            priority = expiry_finding["priority"]
        elif final_qty > 0:
            decision_type = "procure"
            final_decision = f"Order {final_qty} units."
        elif promo_finding:
            decision_type = promo_finding.get("decision_type", "promotion")
            final_decision = promo_finding.get("recommended_action", "Apply promotion.")

        # Determine Autonomy Risk Level
        risk_level = "Low"
        requires_approval = False
        if highest_risk_level in ["Critical", "High"] or final_qty > 500:
            risk_level = "High"
            requires_approval = True
        elif highest_risk_level == "Medium" or final_qty > 100:
            risk_level = "Medium"
            requires_approval = True

        # 6. Generate Explainability
        reason = self.explainability.generate_reasoning(final_decision, agent_findings, conflicts)
        
        reason += (
            f" [Twin Status] Overall Health: {twin_health}%, Efficiency Score: {eff_score}%, "
            f"Average Rack Health: {rack_health}%, Zone Health: {zone_health}%."
        )

        # 7. Generate Simulations
        simulations = self.simulation.simulate_scenarios(product_id, final_qty, product_price)

        # 8. Generate Knowledge Base Simulation
        kb_outcome = self.knowledge.create_simulated_outcome(decision_type, priority, confidence)

        return {
            "decision": {
                "product_id": product_id,
                "decision_type": decision_type,
                "final_decision": final_decision,
                "decision_reason": reason,
                "executive_score": exec_score,
                "confidence_score": confidence,
                "priority": priority,
                "status": "Pending",
                "agent_findings": json.dumps(agent_findings),
                "conflicts_detected": json.dumps(conflicts),
                "risk_level": risk_level,
                "requires_approval": requires_approval
            },
            "conflicts": conflicts,
            "simulations": simulations,
            "knowledge_outcome": kb_outcome
        }
