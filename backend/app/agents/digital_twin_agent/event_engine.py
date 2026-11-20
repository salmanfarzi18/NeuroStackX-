from sqlalchemy.orm import Session
from app.models.models import (
    DigitalTwinEvent, WarehouseRack, WarehouseZone, VisionAudit, 
    ProductBatch, ExpiryAssessment
)
from datetime import datetime, timedelta

class EventEngine:
    def __init__(self, db: Session):
        self.db = db

    def generate_events(self) -> int:
        now = datetime.utcnow()
        logged_count = 0
        
        def log_event(event_type, description, severity, rack_id=None, product_id=None, zone_id=None):
            nonlocal logged_count
            existing = self.db.query(DigitalTwinEvent).filter(
                DigitalTwinEvent.event_type == event_type,
                DigitalTwinEvent.rack_id == rack_id,
                DigitalTwinEvent.product_id == product_id,
                DigitalTwinEvent.zone_id == zone_id,
                DigitalTwinEvent.created_at >= now - timedelta(minutes=5)
            ).first()
            if not existing:
                evt = DigitalTwinEvent(
                    event_type=event_type,
                    description=description,
                    severity=severity,
                    rack_id=rack_id,
                    product_id=product_id,
                    zone_id=zone_id,
                    created_at=now
                )
                self.db.add(evt)
                logged_count += 1

        # 1. RACK_OVERLOAD / RACK_EMPTY
        racks = self.db.query(WarehouseRack).all()
        for r in racks:
            if r.utilization_percentage > 100:
                log_event("RACK_OVERLOAD", f"Rack {r.rack_code} is overloaded at {r.utilization_percentage:.1f}%. Capacity is {r.capacity}.", "EMERGENCY", rack_id=r.id)
            elif r.utilization_percentage == 0:
                log_event("RACK_EMPTY", f"Rack {r.rack_code} is completely empty.", "INFO", rack_id=r.id)
                
        # 2. ZONE_CONGESTION
        zones = self.db.query(WarehouseZone).all()
        for z in zones:
            if z.utilization_percentage > 90:
                log_event("ZONE_CONGESTION", f"Zone {z.zone_name} is congested at {z.utilization_percentage:.1f}% capacity.", "CRITICAL", zone_id=z.id)

        # 3. INVENTORY_MISMATCH / MISSING_PRODUCT
        audits = self.db.query(VisionAudit).all()
        for a in audits:
            if a.status == "MISMATCH":
                log_event("INVENTORY_MISMATCH", f"Vision Audit mismatch for {a.product_name}: DB={a.database_quantity}, Camera={a.detected_quantity}.", "WARNING", product_id=a.product_id)
            if a.detected_quantity == 0 and a.database_quantity > 0:
                log_event("MISSING_PRODUCT", f"Product {a.product_name} is completely missing from physical shelves.", "CRITICAL", product_id=a.product_id)
                
        # 4. EXPIRY_CLUSTER
        from app.models.models import RackProduct
        expired_batches = self.db.query(ProductBatch).filter(ProductBatch.expiry_date <= now, ProductBatch.quantity > 0).all()
        expired_batch_ids = [b.id for b in expired_batches]
        
        for r in racks:
            expired_in_rack = self.db.query(RackProduct).filter(
                RackProduct.rack_id == r.id,
                RackProduct.batch_id.in_(expired_batch_ids)
            ).count()
            if expired_in_rack >= 2:
                log_event("EXPIRY_CLUSTER", f"Rack {r.rack_code} has {expired_in_rack} expired batches. High risk of contamination or stock deterioration.", "CRITICAL", rack_id=r.id)

        self.db.commit()
        return logged_count
