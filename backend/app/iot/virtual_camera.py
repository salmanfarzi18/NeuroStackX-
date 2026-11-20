import random
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import Product, Inventory

class VirtualCameraESP32CAM:
    """Simulates an ESP32-CAM running onboard computer vision (YOLO + OCR + Barcode)."""

    def __init__(self, device_id: str, rack_code: str):
        self.device_id = device_id
        self.rack_code = rack_code
        self.failure_rate = 0.02 # 2% failure rate

    def capture_and_scan(self, db: Session) -> dict:
        """Simulates camera capture and returns vision intelligence results (barcodes, OCR, audit)."""
        if random.random() < self.failure_rate:
            raise IOError(f"ESP32-CAM {self.device_id} camera sensor timeout or frame capture failed.")

        # Find products on this rack
        products = db.query(Product).filter(
            (Product.rack_location.ilike(f"%{self.rack_code}%")) |
            (Product.rack_location.ilike(f"%{self.rack_code.replace('-', ' ')}%"))
        ).all()

        detections = []
        barcode_scans = []
        ocr_scans = []
        audit_mismatch = False
        audit_details = ""

        if products:
            for p in products:
                inv = db.query(Inventory).filter(Inventory.product_id == p.id).first()
                db_qty = inv.quantity_on_hand if inv else 0
                
                # Camera detects a slightly different count occasionally to simulate mismatches/theft/misplacement
                if random.random() < 0.15 and db_qty > 2: # 15% chance of mismatch
                    detected_qty = db_qty + random.choice([-1, 1, -2])
                    audit_mismatch = True
                    audit_details = f"Visual audit counted {detected_qty} units of SKU {p.sku}, but DB expects {db_qty}."
                else:
                    detected_qty = db_qty

                detections.append({
                    "product_id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "expected_qty": db_qty,
                    "detected_qty": detected_qty,
                    "confidence": round(random.uniform(0.92, 0.99), 2)
                })

                # Simulate barcode decode
                barcode_scans.append({
                    "sku": p.sku,
                    "format": "EAN_13",
                    "raw_data": f"978020137962{p.id % 10}",
                    "confidence": round(random.uniform(0.95, 1.0), 2)
                })

                # Simulate OCR packaging text extraction
                ocr_scans.append({
                    "sku": p.sku,
                    "text_found": f"PROD: {p.name[:10].upper()} | EXP: 2027-12 | QTY: {detected_qty}",
                    "confidence": round(random.uniform(0.85, 0.95), 2)
                })
        else:
            # Empty rack or no products mapped
            audit_details = "Rack appears empty; no matching products in database location."

        return {
            "device_id": self.device_id,
            "rack_code": self.rack_code,
            "timestamp": datetime.utcnow().isoformat(),
            "image_url": f"/api/iot/camera/stream/{self.device_id}",
            "detections": detections,
            "barcode_scans": barcode_scans,
            "ocr_scans": ocr_scans,
            "audit_mismatch": audit_mismatch,
            "audit_details": audit_details
        }
