from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.models.models import Product, Inventory, Sale, Recommendation, PromotionRecommendation
from app.agents.slow_moving_agent.analyzer import SlowMovingAnalyzer
from app.agents.slow_moving_agent.rules import SlowMovingRules
from app.agents.slow_moving_agent.utils import logger
from app.agents.orchestrator.collaboration import log_collaboration

class SlowMovingAgentService:
    def __init__(self, db: Session):
        self.db = db

    def _get_sales_30d(self, product_id: int) -> int:
        """Gets total sales for a product in the last 30 days."""
        cutoff = datetime.utcnow() - timedelta(days=30)
        total = self.db.query(func.coalesce(func.sum(Sale.quantity), 0)).filter(
            Sale.product_id == product_id,
            Sale.sale_date >= cutoff
        ).scalar()
        return int(total or 0)

    def run_for_product(self, product_id: int, demand_summary: dict = None) -> list:
        """Runs slow moving analysis for a single product."""
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return []

        inv = self.db.query(Inventory).filter(Inventory.product_id == product_id).first()
        current_stock = inv.quantity_on_hand if inv else 0
        sales_30d = self._get_sales_30d(product_id)

        classification = "Normal"
        if demand_summary:
            classification = demand_summary.get("demand_classification", "Normal")
        elif SlowMovingRules.is_dead_stock(sales_30d, current_stock):
            classification = "Dead Stock"
        elif SlowMovingRules.is_slow_moving(sales_30d, current_stock):
            classification = "Slow Moving"

        if classification not in ["Slow Moving", "Dead Stock"]:
            return []

        # Log collaboration
        log_collaboration(
            db=self.db,
            source_agent="demand_agent",
            target_agent="slow_moving_agent",
            product_id=product_id,
            shared_data={"classification": classification, "sales_30d": sales_30d, "current_stock": current_stock},
            reason=f"Product classified as '{classification}' — promotion analysis triggered."
        )

        suggestions = SlowMovingAnalyzer.analyze(current_stock, sales_30d, product.name)
        confidence = 0.82

        # Clear old data
        self.db.query(PromotionRecommendation).filter(PromotionRecommendation.product_id == product_id).delete()
        self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "slow_moving_agent"
        ).delete()

        results = []
        for suggestion in suggestions:
            promo = PromotionRecommendation(
                product_id=product_id,
                batch_id=None,
                risk_source="SLOW_MOVING",
                risk_level="HIGH" if classification == "Dead Stock" else "MEDIUM",
                recommended_campaign=suggestion["type"].upper(),
                expected_revenue=0.0,
                expected_loss_prevented=suggestion["expected_reduction"],
                confidence_score=confidence,
                status="PENDING",
                created_at=datetime.utcnow()
            )
            self.db.add(promo)

            unified_rec = Recommendation(
                product_id=product_id,
                type="promotion",
                title=f"{suggestion['type'].replace('_', ' ').title()}: {product.name}",
                description=suggestion["text"],
                action_status="pending",
                impact_score=suggestion["expected_reduction"] / max(1, current_stock),
                confidence_score=confidence,
                priority="High" if classification == "Dead Stock" else "Medium",
                agent_id="slow_moving_agent",
                created_at=datetime.utcnow()
            )
            self.db.add(unified_rec)

            results.append({
                "agent_name": "slow_moving_agent",
                "product_id": product_id,
                "recommendation": suggestion["text"],
                "confidence_score": confidence,
                "priority": "High" if classification == "Dead Stock" else "Medium",
                "generated_at": datetime.utcnow().isoformat(),
                **suggestion
            })

        self.db.commit()
        logger.info(f"Slow Moving Analysis complete for product {product_id}: {len(suggestions)} suggestions.")
        return results
