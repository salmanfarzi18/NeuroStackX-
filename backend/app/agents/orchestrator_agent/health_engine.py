from sqlalchemy.orm import Session
from app.models.models import Product, ProductBatch, VisionAudit, Recommendation, WarehouseHealthHistory
from datetime import datetime

class HealthEngine:
    def __init__(self, db: Session):
        self.db = db

    def calculate_health(self) -> dict:
        """
        Calculates sub-health scores (0-100) and overall score, saving the result to health history.
        """
        now = datetime.utcnow()
        products = self.db.query(Product).all()
        total_products = len(products) if products else 1

        # 1. Inventory Health
        # Deduct 5 points per product with stock <= safety buffer or safety stockout
        inv_score = 100
        low_stock_count = 0
        for p in products:
            if p.inventory and p.inventory.quantity_on_hand <= 15:
                low_stock_count += 1
        inv_score = max(0, 100 - (low_stock_count * 5))

        # 2. Expiry Health
        # Deduct 10 points per expired batch, 3 per near-expiry
        expired_batches = self.db.query(ProductBatch).filter(ProductBatch.expiry_date <= now, ProductBatch.quantity > 0).count()
        from datetime import timedelta
        near_expiry_batches = self.db.query(ProductBatch).filter(
            ProductBatch.expiry_date > now,
            ProductBatch.expiry_date <= now + timedelta(days=30),
            ProductBatch.quantity > 0
        ).count()
        expiry_score = max(0, 100 - (expired_batches * 10) - (near_expiry_batches * 3))

        # 3. Promotion Health
        # Deduct 5 points for slow-moving products without promotions
        slow_moving_recs = self.db.query(Recommendation).filter(Recommendation.agent_id == "slow_moving_agent").count()
        active_promos = self.db.query(Recommendation).filter(Recommendation.agent_id == "promotion_agent", Recommendation.action_status == "Approved").count()
        unpromoted_slow = max(0, slow_moving_recs - active_promos)
        promotion_score = max(0, 100 - (unpromoted_slow * 5))

        # 4. Demand Health
        # Deduct 10 points for each predicted stock-out
        stockout_count = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Stock-Out%")
        ).count()
        demand_score = max(0, 100 - (stockout_count * 10))

        # 5. Vision Health
        # Deduct 10 per mismatch, 15 per missing shelf product
        mismatches = self.db.query(VisionAudit).filter(VisionAudit.status == "MISMATCH").count()
        missing = self.db.query(VisionAudit).filter(VisionAudit.detected_quantity == 0, VisionAudit.database_quantity > 0).count()
        vision_score = max(0, 100 - (mismatches * 10) - (missing * 15))

        # 6. Procurement Health
        # Deduct 5 per pending procurement reorder
        pending_orders = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "procurement_agent",
            Recommendation.action_status == "Pending"
        ).count()
        procurement_score = max(0, 100 - (pending_orders * 5))

        # 7. Supplier Health
        # Deduct 15 points per supplier risk recommendations
        supplier_risks = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Supplier%")
        ).count()
        supplier_score = max(0, 100 - (supplier_risks * 15))

        # 8. Overall Health (Weighted)
        # Weights: Inventory (20%), Expiry (20%), Vision (15%), Demand (15%), Procurement (10%), Supplier (10%), Promotion (10%)
        overall_score = (
            (inv_score * 0.20) +
            (expiry_score * 0.20) +
            (vision_score * 0.15) +
            (demand_score * 0.15) +
            (procurement_score * 0.10) +
            (supplier_score * 0.10) +
            (promotion_score * 0.10)
        )
        overall_score = round(overall_score, 1)

        # Log to history
        history = WarehouseHealthHistory(
            overall_score=overall_score,
            inventory_score=inv_score,
            expiry_score=expiry_score,
            promotion_score=promotion_score,
            vision_score=vision_score,
            demand_score=demand_score,
            created_at=datetime.utcnow()
        )
        self.db.add(history)
        self.db.commit()

        return {
            "overall_score": overall_score,
            "inventory_score": inv_score,
            "expiry_score": expiry_score,
            "promotion_score": promotion_score,
            "vision_score": vision_score,
            "demand_score": demand_score,
            "procurement_score": procurement_score,
            "supplier_score": supplier_score
        }
