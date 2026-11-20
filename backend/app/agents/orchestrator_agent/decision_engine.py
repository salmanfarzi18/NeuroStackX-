from sqlalchemy.orm import Session
from app.models.models import WarehouseDecision, Recommendation, Product, ProductBatch, VisionAudit
from .priority_engine import PriorityEngine
from datetime import datetime

class DecisionEngine:
    def __init__(self, db: Session):
        self.db = db
        self.priority_engine = PriorityEngine(db)

    def generate_decisions(self) -> int:
        """
        Gathers recommendations, logs, and audit results and generates unified
        decisions in the warehouse_decisions table.
        Returns the number of new decisions generated.
        """
        now = datetime.utcnow()
        new_decisions_count = 0

        # Helper to log unique decision
        def log_decision(decision_type, priority, source_agent, title, description, recommended_action, confidence):
            nonlocal new_decisions_count
            existing = self.db.query(WarehouseDecision).filter(
                WarehouseDecision.decision_type == decision_type,
                WarehouseDecision.title == title,
                WarehouseDecision.status == "Pending"
            ).first()
            if not existing:
                decision = WarehouseDecision(
                    decision_type=decision_type,
                    priority=priority,
                    source_agent=source_agent,
                    title=title,
                    description=description,
                    recommended_action=recommended_action,
                    status="Pending",
                    confidence=confidence,
                    created_at=now,
                    updated_at=now
                )
                self.db.add(decision)
                new_decisions_count += 1

        # 1. Expired Products -> Remove Expired Products
        expired_batches = self.db.query(ProductBatch).filter(ProductBatch.expiry_date <= now, ProductBatch.quantity > 0).all()
        for batch in expired_batches:
            title = f"Remove Expired {batch.product.name if batch.product else 'Product'}"
            desc = f"Batch #{batch.batch_number} of {batch.product.name if batch.product else 'Product'} expired on {batch.expiry_date.strftime('%Y-%m-%d')}."
            rec_action = f"Dispose of {batch.quantity} units of batch #{batch.batch_number} immediately."
            log_decision("Remove Expired Products", "P1", "Expiry Agent", title, desc, rec_action, 1.0)

        # 2. Stockout Risks -> Increase Procurement
        reorder_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "procurement_agent",
            Recommendation.action_status == "Pending"
        ).all()
        for rec in reorder_recs:
            priority = self.priority_engine.evaluate_priority(rec.product_id)
            title = f"Approve Reorder for {rec.product.name if rec.product else 'Product'}"
            desc = f"Reorder recommended by Procurement Agent: {rec.description}"
            rec_action = f"Place purchase order to restock {rec.product.name if rec.product else 'Product'}."
            log_decision("Increase Procurement", priority, "Procurement Agent", title, desc, rec_action, rec.confidence_score)

        # 3. Expiry Risks -> Launch Promotion
        from datetime import timedelta
        near_expiry_batches = self.db.query(ProductBatch).filter(
            ProductBatch.expiry_date > now,
            ProductBatch.expiry_date <= now + timedelta(days=30),
            ProductBatch.quantity > 0
        ).all()
        for batch in near_expiry_batches:
            title = f"Markdown Promotion for Near-Expiry {batch.product.name if batch.product else 'Product'}"
            desc = f"Batch #{batch.batch_number} of {batch.product.name if batch.product else 'Product'} expires in less than 30 days ({batch.expiry_date.strftime('%Y-%m-%d')})."
            rec_action = f"Run clearance campaign with 30% markdown to sell off remaining {batch.quantity} units."
            log_decision("Launch Promotion", "P3", "Expiry Agent", title, desc, rec_action, 0.85)

        # 4. Vision Mismatches -> Audit Inventory
        mismatches = self.db.query(VisionAudit).filter(VisionAudit.status == "MISMATCH").all()
        for m in mismatches:
            title = f"Run Stock Count Audit for {m.product_name}"
            desc = f"Physical mismatch found by Vision Agent: Detected {m.detected_quantity} vs System {m.database_quantity}."
            rec_action = f"Initiate immediate barcode scan and audit at shelf location."
            log_decision("Audit Inventory", "P4", "Vision Agent", title, desc, rec_action, 0.95)

        # 5. Slow Moving -> Launch Promotion
        slow_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "slow_moving_agent",
            Recommendation.action_status == "Pending"
        ).all()
        for rec in slow_recs:
            title = f"Excess Clearance for Slow-Moving {rec.product.name if rec.product else 'Product'}"
            desc = f"Excess inventory risk identified: {rec.description}"
            rec_action = f"Run bundled promotion to increase stock turnover."
            log_decision("Launch Promotion", "P6", "Slow Moving Agent", title, desc, rec_action, rec.confidence_score)

        # 6. Supplier Risks -> Change Supplier
        supplier_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Supplier%"),
            Recommendation.action_status == "Pending"
        ).all()
        for rec in supplier_recs:
            title = f"Evaluate Alternate Supplier for {rec.product.name if rec.product else 'Product'}"
            desc = f"Critical risk detected from current supplier: {rec.description}"
            rec_action = "Seek secondary suppliers or request safety compliance audits."
            log_decision("Change Supplier", "P7", "Risk Agent", title, desc, rec_action, rec.confidence_score)

        self.db.commit()
        return new_decisions_count
