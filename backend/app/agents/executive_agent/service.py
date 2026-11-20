import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.models import (
    Product, 
    InventoryRecommendation, 
    CostRecommendation, 
    RiskAssessment, 
    PromotionRecommendation,
    ExecutiveDecision,
    ExecutiveConflict,
    ExecutiveSimulation,
    ExecutiveKnowledgeBase,
    ExpiryAssessment
)
from app.agents.demand_agent.service import DemandAgentService
from .decision_engine import ExecutiveDecisionEngine

logger = logging.getLogger("executive_agent")
logger.setLevel(logging.INFO)

class ExecutiveAgentService:
    def __init__(self, db: Session):
        self.db = db
        self.engine = ExecutiveDecisionEngine()
        self.demand_service = DemandAgentService(db)

    def run_executive_cycle(self):
        """
        Runs the Executive Agent for all products with pending data.
        """
        # Fetch products that have active recommendations from other agents
        from app.models.models import ExpiryAssessment, Recommendation, Product
        
        # Simplified for Phase 10: Just run for all products that have some active issue
        products = self.db.query(Product).all()
        for p in products:
            try:
                self.run_for_product(p.id)
            except Exception as e:
                pass

    def run_for_product(self, product_id: int) -> Dict[str, Any]:
        """
        Gathers all agent outputs for a product and generates an Executive Decision.
        """
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None

        # 1. Gather Inputs
        # Demand
        demand_summary = None
        try:
            summary = self.demand_service.get_demand_summary(product_id)
            if summary and summary.get("forecast_7_day") is not None:
                demand_summary = summary
        except Exception as e:
            logger.warning(f"Could not fetch demand summary for product {product_id}: {e}")

        # Inventory
        inv_rec = self.db.query(InventoryRecommendation).filter(InventoryRecommendation.product_id == product_id).order_by(InventoryRecommendation.created_at.desc()).first()
        inv_dict = {
            "current_stock": inv_rec.current_stock,
            "recommended_order_quantity": inv_rec.recommended_order_quantity,
            "inventory_health_score": inv_rec.inventory_health_score
        } if inv_rec else None

        # Cost
        cost_rec = self.db.query(CostRecommendation).filter(CostRecommendation.product_id == product_id).order_by(CostRecommendation.created_at.desc()).first()
        cost_dict = {
            "selected_supplier": cost_rec.selected_supplier,
            "estimated_savings": cost_rec.estimated_savings,
            "budget_status": cost_rec.budget_status
        } if cost_rec else None

        # Risk
        risk_assessments = self.db.query(RiskAssessment).filter(RiskAssessment.product_id == product_id).order_by(RiskAssessment.created_at.desc()).limit(3).all()
        risk_list = [
            {
                "risk_type": r.risk_type,
                "risk_level": r.risk_level,
                "risk_score": r.risk_score
            } for r in risk_assessments
        ]

        # Slow Moving (Promotion)
        promo_rec = self.db.query(PromotionRecommendation).filter(PromotionRecommendation.product_id == product_id).order_by(PromotionRecommendation.created_at.desc()).first()
        promo_dict = {
            "recommendation_type": promo_rec.recommended_campaign,
            "recommendation_text": f"Run {promo_rec.recommended_campaign} to prevent loss.",
            "confidence_score": promo_rec.confidence_score
        } if promo_rec else None

        # Expiry
        expiry_assessment = self.db.query(ExpiryAssessment).filter(ExpiryAssessment.product_id == product_id, ExpiryAssessment.status == "ACTIVE").order_by(ExpiryAssessment.days_remaining.asc()).first()
        expiry_dict = {
            "risk_score": expiry_assessment.risk_score,
            "risk_level": expiry_assessment.risk_level,
            "priority": expiry_assessment.priority_level,
            "estimated_loss": expiry_assessment.estimated_loss,
            "estimated_recovery": expiry_assessment.estimated_recovery_value,
            "recommendation": expiry_assessment.recommendation,
            "action_required": expiry_assessment.action_required
        } if expiry_assessment else None

        # 1b. Gather Digital Twin Operational Metrics
        twin_health = 100.0
        rack_health = 100.0
        zone_health = 100.0
        util_trends = "Stable"
        opt_suggs = []
        twin_events = []
        eff_score = 100.0
        
        try:
            from app.agents.digital_twin_agent.service import DigitalTwinService
            dt_service = DigitalTwinService(self.db)
            dt_data = dt_service.get_dashboard_data()
            twin_health = dt_data["health"]["overall_score"]
            rack_health = dt_data["health"]["rack_utilization"]
            zone_health = dt_data["health"]["zone_utilization"]
            util_trends = dt_data["predictions"]["growth_trend"]
            opt_suggs = dt_data["optimizations"]
            twin_events = dt_data["events"]
            eff_score = dt_data["efficiency"]
        except Exception as e:
            logger.warning(f"Could not fetch Digital Twin data: {e}")

        # Generate AgentFinding models for standard schema input
        import json
        from datetime import datetime
        from app.agents.schemas import AgentFinding
        now_str = datetime.utcnow().isoformat()
        
        agent_findings = []
        
        if demand_summary:
            agent_findings.append(AgentFinding(
                agent_name="demand_agent",
                decision_type="forecast",
                decision="Forecasted demand",
                priority="Medium",
                confidence=demand_summary.get("confidence_score", 0.5),
                reason="Calculated from historical sales",
                evidence={"forecast_7_day": demand_summary.get("forecast_7_day"), "forecast_30_day": demand_summary.get("forecast_30_day")},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=0.0,
                risk_level="Low",
                recommended_action="Prepare for forecasted volume",
                requires_approval=False,
                timestamp=now_str
            ))
            
        if inv_rec:
            qty = inv_rec.recommended_order_quantity
            agent_findings.append(AgentFinding(
                agent_name="inventory_agent",
                decision_type="procure",
                decision=f"Order {qty} units",
                priority="High" if qty > 0 else "Low",
                confidence=0.9,
                reason="Inventory below safety stock",
                evidence={"current_stock": inv_rec.current_stock, "recommended_qty": qty, "health": inv_rec.inventory_health_score},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=qty * float(product.price),
                risk_level="Medium" if qty > 0 else "Low",
                recommended_action=f"Order {qty} units",
                requires_approval=True if qty > 0 else False,
                timestamp=now_str
            ))

        if cost_rec:
            budget = cost_rec.budget_status
            agent_findings.append(AgentFinding(
                agent_name="cost_agent",
                decision_type="budget_check",
                decision=f"Budget is {budget}",
                priority="High" if budget != "Within Budget" else "Low",
                confidence=0.95,
                reason=f"Estimated savings: {cost_rec.estimated_savings}",
                evidence={"supplier": cost_rec.selected_supplier, "savings": cost_rec.estimated_savings, "budget": budget},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=cost_rec.estimated_savings,
                risk_level="High" if budget != "Within Budget" else "Low",
                recommended_action="Proceed if within budget",
                requires_approval=False,
                timestamp=now_str
            ))

        for r in risk_assessments:
            agent_findings.append(AgentFinding(
                agent_name="risk_agent",
                decision_type="risk_assessment",
                decision=r.risk_type,
                priority=r.risk_level,
                confidence=0.85,
                reason=r.risk_type,
                evidence={"level": r.risk_level, "score": r.risk_score},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=0.0,
                risk_level=r.risk_level,
                recommended_action="Mitigate risk",
                requires_approval=True if r.risk_level in ["High", "Critical"] else False,
                timestamp=now_str
            ))

        if promo_rec:
            agent_findings.append(AgentFinding(
                agent_name="promotion_agent",
                decision_type=promo_rec.recommended_campaign,
                decision="Run promotion",
                priority="Medium",
                confidence=promo_rec.confidence_score,
                reason="Slow moving or expiring inventory",
                evidence={"expected_revenue": promo_rec.expected_revenue, "expected_loss_prevented": promo_rec.expected_loss_prevented},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=promo_rec.expected_revenue,
                risk_level="Low",
                recommended_action=promo_rec.recommended_campaign,
                requires_approval=False,
                timestamp=now_str
            ))

        if expiry_dict:
            agent_findings.append(AgentFinding(
                agent_name="expiry_agent",
                decision_type="expiry_action",
                decision=expiry_dict["recommendation"],
                priority=expiry_dict["priority"],
                confidence=0.9,
                reason="Approaching expiry date",
                evidence={"risk_score": expiry_dict["risk_score"], "estimated_loss": expiry_dict["estimated_loss"]},
                affected_products=[product_id],
                estimated_cost=0.0,
                estimated_benefit=expiry_dict["estimated_recovery"],
                risk_level=expiry_dict["risk_level"],
                recommended_action=expiry_dict["action_required"],
                requires_approval=True if expiry_dict["risk_level"] in ["CRITICAL", "EMERGENCY", "EXPIRED"] else False,
                timestamp=now_str
            ))

        # 2. Run Executive Engine
        result = self.engine.process_product(
            product_id=product_id,
            product_price=float(product.price),
            agent_findings=[f.dict() for f in agent_findings],
            twin_health=twin_health,
            rack_health=rack_health,
            zone_health=zone_health,
            util_trends=util_trends,
            opt_suggs=opt_suggs,
            twin_events=twin_events,
            eff_score=eff_score
        )

        # 3. Store Results
        # Save Decision
        dec_data = result["decision"]
        db_decision = ExecutiveDecision(**dec_data)
        self.db.add(db_decision)
        self.db.commit()
        self.db.refresh(db_decision)
        
        # Save Conflicts
        for c in result["conflicts"]:
            c["product_id"] = product_id
            db_conflict = ExecutiveConflict(**c)
            self.db.add(db_conflict)
            
        # Save Simulations
        for s in result["simulations"]:
            s["product_id"] = product_id
            db_sim = ExecutiveSimulation(**s)
            self.db.add(db_sim)
            
        # Save Knowledge Base entry
        kb_data = result["knowledge_outcome"]
        kb_data["decision_id"] = db_decision.id
        db_kb = ExecutiveKnowledgeBase(**kb_data)
        self.db.add(db_kb)
        
        self.db.commit()

        # Build response dict
        response = {
            "decision": {
                "id": db_decision.id,
                "product_id": product_id,
                "decision_type": db_decision.decision_type,
                "final_decision": db_decision.final_decision,
                "decision_reason": db_decision.decision_reason,
                "executive_score": db_decision.executive_score,
                "confidence_score": db_decision.confidence_score,
                "priority": db_decision.priority,
                "status": db_decision.status,
                "created_at": db_decision.created_at
            },
            "conflicts": result["conflicts"],
            "simulations": result["simulations"]
        }
        
        return response

    def get_decisions(self) -> List[Dict]:
        return self.db.query(ExecutiveDecision).order_by(ExecutiveDecision.created_at.desc()).all()

    def get_conflicts(self) -> List[Dict]:
        return self.db.query(ExecutiveConflict).order_by(ExecutiveConflict.created_at.desc()).all()
        
    def get_simulations(self) -> List[Dict]:
        return self.db.query(ExecutiveSimulation).order_by(ExecutiveSimulation.created_at.desc()).all()
        
    def get_knowledge_base(self) -> List[Dict]:
        return self.db.query(ExecutiveKnowledgeBase).order_by(ExecutiveKnowledgeBase.created_at.desc()).all()
