from sqlalchemy.orm import Session
from app.models.models import Product, ProductBatch, VisionAudit, InventoryRecommendation
from datetime import datetime, timedelta

class PriorityEngine:
    def __init__(self, db: Session):
        self.db = db

    def evaluate_priority(self, product_id: int) -> str:
        """
        Evaluates and returns the highest priority level (P1-P7) for a specific product.
        If no risk applies, returns "P7" (or default).
        """
        # P1: Expired Products
        now = datetime.utcnow()
        expired_batches = self.db.query(ProductBatch).filter(
            ProductBatch.product_id == product_id,
            ProductBatch.expiry_date <= now,
            ProductBatch.quantity > 0
        ).all()
        if expired_batches:
            return "P1"

        # P2: Stock-Out Risk
        # Check if inventory is <= 0 or if there's a low stock prediction
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if product and product.inventory:
            qty = product.inventory.quantity_on_hand
            # Try to get fast moving assessments / days until stockout
            # If days to stockout <= 3, it is P2
            from app.models.models import Recommendation
            stockout_recs = self.db.query(Recommendation).filter(
                Recommendation.product_id == product_id,
                Recommendation.agent_id == "risk_agent",
                Recommendation.title.like("%Stock-Out%") | Recommendation.description.like("%stockout%")
            ).first()
            if qty <= 3 or stockout_recs:
                return "P2"

        # P3: Emergency Expiry (Days to expiry <= 15)
        near_expiry_batches = self.db.query(ProductBatch).filter(
            ProductBatch.product_id == product_id,
            ProductBatch.expiry_date > now,
            ProductBatch.expiry_date <= now + timedelta(days=15),
            ProductBatch.quantity > 0
        ).all()
        if near_expiry_batches:
            return "P3"

        # P4: Inventory Mismatch (Vision Audit mismatch)
        vision_mismatches = self.db.query(VisionAudit).filter(
            VisionAudit.product_id == product_id,
            VisionAudit.status == "MISMATCH"
        ).all()
        if vision_mismatches:
            return "P4"

        # P5: Demand Surge (Growth percentage >= 50% or explosive demand)
        # Check recommendations from fast moving agent
        from app.models.models import Recommendation
        surge_recs = self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "fast_moving_agent",
            Recommendation.title.like("%Demand%") | Recommendation.description.like("%growth%")
        ).first()
        if surge_recs:
            return "P5"

        # P6: Promotion Opportunity (Slow moving with high stock)
        slow_recs = self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "slow_moving_agent"
        ).first()
        if slow_recs:
            return "P6"

        # P7: Procurement Recommendation
        procure_recs = self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.agent_id == "procurement_agent"
        ).first()
        if procure_recs:
            return "P7"

        return "P7"
