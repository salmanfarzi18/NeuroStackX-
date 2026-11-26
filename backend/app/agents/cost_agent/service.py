from sqlalchemy.orm import Session
from datetime import datetime
from app.models.models import Product, Supplier, Recommendation, CostRecommendation, InventoryRecommendation
from app.agents.cost_agent.analyzer import CostAnalyzer
from app.agents.cost_agent.utils import logger
from app.agents.orchestrator.collaboration import log_collaboration

class CostAgentService:
    def __init__(self, db: Session):
        self.db = db

    def run_for_product(self, product_id: int, inventory_rec: dict = None) -> dict:
        """Runs cost optimization for a single product."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return {}

        # Get order quantity from inventory agent output
        if inventory_rec and inventory_rec.get("recommended_order_quantity", 0) > 0:
            order_quantity = inventory_rec["recommended_order_quantity"]
        else:
            inv_db = self.db.query(InventoryRecommendation).filter(InventoryRecommendation.product_id == product_id).first()
            order_quantity = inv_db.recommended_order_quantity if inv_db else 50

        # Log collaboration from inventory agent
        log_collaboration(
            db=self.db,
            source_agent="inventory_agent",
            target_agent="cost_agent",
            product_id=product_id,
            shared_data={"recommended_order_quantity": order_quantity},
            reason=f"Recommended order quantity = {order_quantity} units for cost evaluation."
        )

        unit_price = float(product.price)
        supplier = self.db.query(Supplier).filter(Supplier.id == product.supplier_id).first()
        supplier_name = supplier.name if supplier else "Unknown Supplier"
        supplier_id = supplier.id if supplier else None

        analysis = CostAnalyzer.analyze(unit_price, order_quantity, supplier_name, product_id)
        confidence = 0.88

        # Save to CostRecommendations table
        self.db.query(CostRecommendation).filter(CostRecommendation.product_id == product_id).delete()

        cost_rec = CostRecommendation(
            product_id=product_id,
            supplier_id=supplier_id,
            selected_supplier=analysis["selected_supplier"],
            procurement_cost=analysis["procurement_cost"],
            estimated_savings=analysis["estimated_savings"],
            budget_status=analysis["budget_status"],
            confidence_score=confidence,
            created_at=datetime.utcnow()
        )
        self.db.add(cost_rec)

        # Standard unified recommendation
        self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "cost_agent"
        ).delete()

        priority = "Low"
        if analysis["budget_status"] == "Significantly Over Budget":
            priority = "Critical"
        elif analysis["budget_status"] == "Over Budget":
            priority = "High"
        elif analysis["estimated_savings"] > 0:
            priority = "Medium"

        savings_text = f"INR {analysis['estimated_savings']:.2f}" if analysis["estimated_savings"] > 0 else "No savings"
        description = (
            f"Procurement cost: INR {analysis['procurement_cost']:.2f} for {order_quantity} units. "
            f"Selected supplier: {analysis['selected_supplier']}. "
            f"Savings: {savings_text}. Budget: {analysis['budget_status']}."
        )

        unified_rec = Recommendation(
            product_id=product_id,
            type="procurement",
            title=f"Cost Optimization for {product.name}",
            description=description,
            action_status="pending",
            impact_score=min(1.0, analysis["estimated_savings"] / max(1, analysis["procurement_cost"])),
            confidence_score=confidence,
            priority=priority,
            agent_id="cost_agent",
            created_at=datetime.utcnow()
        )
        self.db.add(unified_rec)
        self.db.commit()

        logger.info(f"Cost Optimization complete for product {product_id} (Savings: {savings_text})")

        return {
            "agent_name": "cost_agent",
            "product_id": product_id,
            "recommendation": description,
            "confidence_score": confidence,
            "priority": priority,
            "generated_at": datetime.utcnow().isoformat(),
            **analysis
        }
