from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
from app.models.models import (
    ProcurementPlan, ExecutiveDecision, CostRecommendation, InventoryRecommendation,
    Product, Supplier, RiskAssessment
)
from app.agents.procurement_agent.schemas import ProcurementPlanCreate

class ProcurementAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_procurement_generation(self) -> list[ProcurementPlan]:
        """
        Scans Executive Decisions that are 'Pending' or 'Approved' with decision_type='procure'.
        Generates ProcurementPlans and updates the decision status to 'Generated'.
        """
        # Find decisions that need procurement plans
        decisions = self.db.query(ExecutiveDecision).filter(
            ExecutiveDecision.decision_type == "procure",
            ExecutiveDecision.status == "Approved"
        ).all()

        plans_generated = []

        for decision in decisions:
            # Check if plan already exists
            existing_plan = self.db.query(ProcurementPlan).filter(
                ProcurementPlan.executive_decision_id == decision.id
            ).first()
            if existing_plan:
                decision.status = "Generated"
                continue

            # Fetch related data
            inv_rec = self.db.query(InventoryRecommendation).filter(
                InventoryRecommendation.product_id == decision.product_id
            ).order_by(InventoryRecommendation.created_at.desc()).first()
            
            cost_rec = self.db.query(CostRecommendation).filter(
                CostRecommendation.product_id == decision.product_id
            ).order_by(CostRecommendation.created_at.desc()).first()
            
            risk_assessments = self.db.query(RiskAssessment).filter(
                RiskAssessment.product_id == decision.product_id
            ).all()

            # Determine fields
            quantity = inv_rec.recommended_order_quantity if inv_rec else 100
            supplier_id = cost_rec.supplier_id if cost_rec else None
            supplier_name = cost_rec.selected_supplier if cost_rec else "Default Supplier"
            
            # Simple fallback extraction if DB relations missing
            if quantity <= 0:
                # Try to extract from text "Order 120 units..."
                try:
                    words = decision.final_decision.split()
                    if "Order" in words:
                        idx = words.index("Order")
                        quantity = int(words[idx+1])
                except Exception:
                    quantity = 100

            expected_cost = cost_rec.procurement_cost if cost_rec else float(quantity * 10.0)
            expected_savings = cost_rec.estimated_savings if cost_rec else 0.0
            
            highest_risk = "Low"
            for r in risk_assessments:
                if r.risk_level in ["Critical", "High"]:
                    highest_risk = r.risk_level
                    if highest_risk == "Critical":
                        break

            # Delivery Date (e.g. 3 to 7 days)
            delivery_days = 3 if highest_risk == "Low" else (5 if highest_risk == "Medium" else 7)
            expected_delivery_date = datetime.utcnow() + timedelta(days=delivery_days)

            explanation = (
                f"Supplier {supplier_name} selected to minimize cost (expected savings: INR {expected_savings:.2f}). "
                f"Quantity {quantity} chosen based on inventory replenishment needs. "
                f"Risk level is {highest_risk}, so delivery is estimated in {delivery_days} days. "
                f"Executive Agent priority: {decision.priority}."
            )

            plan = ProcurementPlan(
                product_id=decision.product_id,
                supplier_id=supplier_id,
                quantity=quantity,
                expected_cost=expected_cost,
                expected_delivery_date=expected_delivery_date,
                priority=decision.priority,
                procurement_risk=highest_risk,
                executive_decision_id=decision.id,
                status="Pending",
                explanation=explanation,
                confidence_score=decision.confidence_score,
                expected_savings=expected_savings
            )

            self.db.add(plan)
            decision.status = "Generated"
            plans_generated.append(plan)

        self.db.commit()
        for p in plans_generated:
            self.db.refresh(p)
            
        return plans_generated

    def get_plans(self):
        plans = self.db.query(ProcurementPlan).order_by(ProcurementPlan.created_at.desc()).all()
        # Enrich with names
        for p in plans:
            p.product_name = p.product.name if p.product else "Unknown Product"
            p.supplier_name = p.supplier.name if p.supplier else "Unknown Supplier"
        return plans
