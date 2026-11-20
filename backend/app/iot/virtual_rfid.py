import random
import uuid
from sqlalchemy.orm import Session
from app.models.models import Product, RFIDTag, RFIDEvent

class VirtualRFIDReaderRC522:
    """Simulates an RC522 RFID reader that scans RFID tags attached to products."""

    def __init__(self, device_id: str, zone_name: str):
        self.device_id = device_id
        self.zone_name = zone_name
        self.failure_rate = 0.005 # 0.5% failure rate

    def scan(self, db: Session, event_type: str = None) -> dict:
        """Simulates scanning an RFID tag. Inserts a record into rfid_events table."""
        if random.random() < self.failure_rate:
            raise IOError(f"RFID Reader {self.device_id} collision or read error.")

        # Determine event type (ENTRY or EXIT) if not specified
        if not event_type:
            event_type = "ENTRY" if "entry" in self.device_id.lower() or "entry" in self.zone_name.lower() else "EXIT"

        # Get a random product from DB to associate with the tag
        product = db.query(Product).order_by(Product.id).first()
        # If no product exists, create a dummy or return none
        if not product:
            return {"error": "No products available in database for RFID simulation"}

        # Find or create an RFID tag for this product
        rfid_tag = db.query(RFIDTag).filter(RFIDTag.product_id == product.id).first()
        if not rfid_tag:
            # Generate a new deterministic UID or random
            uid_str = f"E200{product.id:04d}BF{random.randint(1000, 9999)}"
            rfid_tag = RFIDTag(rfid_uid=uid_str, product_id=product.id)
            db.add(rfid_tag)
            db.commit()
            db.refresh(rfid_tag)
        
        # Create the RFID Event
        rfid_event = RFIDEvent(
            rfid_uid=rfid_tag.rfid_uid,
            device_id=self.device_id,
            event_type=event_type,
            rack_code=product.rack_location
        )
        db.add(rfid_event)
        db.commit()
        db.refresh(rfid_event)

        return {
            "event_id": rfid_event.id,
            "rfid_uid": rfid_tag.rfid_uid,
            "product_id": product.id,
            "product_name": product.name,
            "sku": product.sku,
            "event_type": event_type,
            "rack_code": product.rack_location,
            "timestamp": rfid_event.created_at.isoformat()
        }
