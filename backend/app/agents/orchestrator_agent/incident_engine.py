from sqlalchemy.orm import Session
from app.models.models import WarehouseIncident, Product, ProductBatch, VisionAudit, Recommendation
from datetime import datetime

class IncidentEngine:
    def __init__(self, db: Session):
        self.db = db

    def generate_incidents(self) -> int:
        """
        Scans DB records and automatically logs incidents to the warehouse_incidents table.
        Returns the number of new incidents generated.
        """
        now = datetime.utcnow()
        new_incidents_count = 0

        # Helper to log incident if not already active
        def log_incident(incident_type, severity, product_id, description, recommended_action):
            nonlocal new_incidents_count
            existing = self.db.query(WarehouseIncident).filter(
                WarehouseIncident.incident_type == incident_type,
                WarehouseIncident.product_id == product_id,
                WarehouseIncident.status == "Active"
            ).first()
            
            if not existing:
                incident = WarehouseIncident(
                    incident_type=incident_type,
                    severity=severity,
                    product_id=product_id,
                    description=description,
                    recommended_action=recommended_action,
                    status="Active",
                    created_at=now
                )
                self.db.add(incident)
                new_incidents_count += 1

        # 1. Expired Inventory (EMERGENCY)
        expired_batches = self.db.query(ProductBatch).filter(
            ProductBatch.expiry_date <= now,
            ProductBatch.quantity > 0
        ).all()
        for batch in expired_batches:
            desc = f"Batch #{batch.batch_number} has expired on {batch.expiry_date.strftime('%Y-%m-%d')}."
            rec_action = "Discard expired stock and remove from warehouse shelves immediately."
            log_incident("Expired Inventory", "EMERGENCY", batch.product_id, desc, rec_action)

        # 2. Inventory Mismatch (HIGH)
        mismatches = self.db.query(VisionAudit).filter(VisionAudit.status == "MISMATCH").all()
        for m in mismatches:
            desc = f"Vision count ({m.detected_quantity}) does not match DB quantity ({m.database_quantity}) for {m.product_name}."
            rec_action = "Perform physical audit and adjust system stock count."
            log_incident("Inventory Mismatch", "HIGH", m.product_id, desc, rec_action)

        # 3. Missing Shelf Product (HIGH)
        # Assuming database has some VisionAudits where detected_quantity is 0 but database_quantity > 0
        missing = self.db.query(VisionAudit).filter(
            VisionAudit.detected_quantity == 0,
            VisionAudit.database_quantity > 0
        ).all()
        for item in missing:
            desc = f"Product {item.product_name} is completely missing from its expected shelf layout."
            rec_action = "Check backup storage or relocate product to correct shelf placement."
            log_incident("Missing Shelf Product", "HIGH", item.product_id, desc, rec_action)

        # 4. Stock-Out Risk (CRITICAL)
        # Check active stockout risks in Recommendation
        stockout_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Stock-Out%") | Recommendation.description.like("%stockout%")
        ).all()
        for rec in stockout_recs:
            desc = f"Severe stock-out threat: {rec.description}"
            rec_action = "Approve pending emergency procurement reorder plan."
            log_incident("Stock-Out Risk", "CRITICAL", rec.product_id, desc, rec_action)

        # 5. Demand Spike (MEDIUM)
        # Check fast moving assessments
        spike_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "fast_moving_agent",
            Recommendation.title.like("%Demand%") | Recommendation.description.like("%growth%")
        ).all()
        for rec in spike_recs:
            desc = f"Explosive sales surge detected: {rec.description}"
            rec_action = "Increase safety stock and buffer values to protect against stockout."
            log_incident("Demand Spike", "MEDIUM", rec.product_id, desc, rec_action)

        # 6. Supplier Risk (HIGH)
        supplier_recs = self.db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Supplier%") | Recommendation.description.like("%supplier%")
        ).all()
        for rec in supplier_recs:
            desc = f"Supplier risk warning: {rec.description}"
            rec_action = "Evaluate secondary suppliers to minimize supply chain disruptions."
            log_incident("Supplier Risk", "HIGH", rec.product_id, desc, rec_action)

        self.db.commit()
        return new_incidents_count
