from sqlalchemy.orm import Session
from app.models.models import ExecutiveConflict, Recommendation, Product
from datetime import datetime

class ConflictEngine:
    def __init__(self, db: Session):
        self.db = db

    def resolve_conflicts(self, product_id: int) -> dict:
        """
        Scans all active recommendations for a product, identifies contradictions,
        resolves them, logs to the conflict history, and returns the resolved actions.
        """
        # Fetch recommendations for this product
        recs = self.db.query(Recommendation).filter(
            Recommendation.product_id == product_id,
            Recommendation.action_status == "Pending"
        ).all()

        agents_recs = {r.agent_id: r for r in recs}
        
        # Check for contradictions:
        # Example: Expiry/Promotion wants to sell/clearance, but Procurement wants to reorder.
        has_expiry_risk = "expiry_agent" in agents_recs
        has_promotion_opp = "promotion_agent" in agents_recs
        has_procurement_reorder = "procurement_agent" in agents_recs or "inventory_agent" in agents_recs
        
        conflict_detected = False
        conflict_type = None
        description = ""
        resolution = ""
        confidence = 1.0

        if (has_expiry_risk or has_promotion_opp) and has_procurement_reorder:
            conflict_detected = True
            conflict_type = "Expiry/Clearance vs Procurement Reorder"
            description = (
                f"Procurement/Inventory Agent recommended reordering stock, "
                f"while Expiry/Promotion Agent identified critical inventory that needs clearance/promotions."
            )
            resolution = (
                "CANCEL REORDER. Launch high-priority clearance campaign to deplete near-expiry stock "
                "before importing any new inventory."
            )
            confidence = 0.95
            
            # Update procurement recommendations to Cancelled or Dismissed
            for r in recs:
                if r.agent_id in ["procurement_agent", "inventory_agent"]:
                    r.action_status = "Dismissed"
                    r.description += " [CANCELLED BY ORCHESTRATOR: Near-expiry clearance priority]"
            
            # Update expiry/promotion recommendations to Approved
            for r in recs:
                if r.agent_id in ["expiry_agent", "promotion_agent"]:
                    r.action_status = "Approved"

        # Log the conflict if detected
        if conflict_detected:
            conflict_log = ExecutiveConflict(
                product_id=product_id,
                conflict_type=conflict_type,
                agents_involved=", ".join(agents_recs.keys()),
                conflict_description=description,
                resolution=resolution,
                resolution_confidence=confidence,
                created_at=datetime.utcnow()
            )
            self.db.add(conflict_log)
            self.db.commit()
            
            return {
                "conflict_resolved": True,
                "conflict_type": conflict_type,
                "description": description,
                "resolution": resolution,
                "confidence": confidence
            }

        return {"conflict_resolved": False}
