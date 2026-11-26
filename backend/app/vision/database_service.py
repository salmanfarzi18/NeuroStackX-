import os
import cv2
import uuid
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.config import settings
from app.models.models import VisionDetection, VisionAudit, Product, Inventory

class DatabaseService:
    def __init__(self):
        self.images_dir = (settings.DATA_DIR or Path(__file__).resolve().parent) / "captures"
        os.makedirs(self.images_dir, exist_ok=True)

    def save_image(self, frame, detections) -> tuple:
        total_objects = 0
        unknown_objects = 0
        
        if detections:
            for det in detections:
                bbox = det.get("bbox")
                if bbox:
                    x1, y1, x2, y2 = map(int, bbox)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    product = det.get("product", "Unknown")
                    confidence = det.get("confidence", 0.0)
                    label = f"{product.capitalize()} | {confidence*100:.0f}%"
                    cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                    total_objects += 1
        else:
            # Fallback: find largest contour using OpenCV
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blur = cv2.GaussianBlur(gray, (5, 5), 0)
            _, thresh = cv2.threshold(blur, 60, 255, cv2.THRESH_BINARY_INV)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                if cv2.contourArea(largest) > 500: # Threshold
                    x, y, w, h = cv2.boundingRect(largest)
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(frame, "Unknown Object", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                    total_objects = 1
                    unknown_objects = 1

        filename = f"capture_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.jpg"
        filepath = os.path.join(self.images_dir, filename)
        if not cv2.imwrite(filepath, frame):
            raise OSError("The camera capture could not be saved.")
        return filename, total_objects, unknown_objects

    def process_detection(self, db: Session, detections: list, frame=None):
        from app.vision.tracking_service import tracking_service
        from app.vision.barcode_service import barcode_service
        from app.vision.ocr_service import ocr_service
        
        # Track detections first
        detections = tracking_service.track_detections(detections)

        results = []
        image_path = None
        total_objects = 0
        unknown_objects = 0
        if frame is not None:
            image_path, total_objects, unknown_objects = self.save_image(frame, detections)
            
        # Optional: scan whole frame for barcode/ocr if needed, but we can just use the frame
        overall_ocr = ocr_service.extract_text(frame) if frame is not None else {}
        overall_barcode = barcode_service.scan_barcode(frame) if frame is not None else None

        detected_product_ids = set()
        total_mismatches = 0
        total_expired = 0

        for det in detections:
            product_name = det.get("product", "Unknown")
            count = det.get("count", 1)
            confidence = det.get("confidence", 0.0)
            bbox = det.get("bbox")
            tracker_id = det.get("tracker_id")
            
            barcode = overall_barcode
            batch_num = overall_ocr.get("batch_number", "Unknown")
            expiry_dt = overall_ocr.get("expiry_date", "Unknown")
            mfg_dt = overall_ocr.get("mfg_date", "Unknown")
            mrp = overall_ocr.get("mrp", "Unknown")
            weight = overall_ocr.get("weight", "Unknown")

            new_detection = VisionDetection(
                product_name=product_name,
                detected_count=count,
                confidence=confidence,
                source="Camera 1",
                image_path=image_path,
                barcode=barcode,
                batch_number=batch_num,
                expiry_date=expiry_dt,
                mfg_date=mfg_dt,
                mrp=mrp,
                weight=weight
            )
            db.add(new_detection)
            
            # Inventory Verification via VisionProductMapping
            from app.models.models import VisionProductMapping
            mapping = db.query(VisionProductMapping).filter(
                func.lower(VisionProductMapping.yolo_label) == product_name.lower()
            ).first()

            if mapping is None:
                new_detection.status = "UNKNOWN_PRODUCT"
                db.add(new_detection)
                results.append({
                    "detection": new_detection,
                    "audit": None,
                    "debug": {
                        "yolo_label": product_name,
                        "yolo_confidence": confidence,
                        "yolo_threshold": 0.25,
                        "reason": "No mapping found in database"
                    }
                })
                continue

            product = mapping.product
            product_id = product.id
            detected_product_ids.add(product_id)

            # Update detection with mapped product_id
            new_detection.product_id = product_id

            category = product.category
            supplier_name = product.supplier.name if product.supplier else "Unknown"
            rack_location = product.rack_location if hasattr(product, "rack_location") else "Rack A"
            
            inventory = db.query(Inventory).filter(Inventory.product_id == product.id).first()
            db_qty = inventory.quantity_on_hand if inventory else 0
            
            # If OCR didn't find batch/expiry, fallback to DB
            if batch_num == "Unknown" or expiry_dt == "Unknown":
                from app.models.models import ProductBatch
                batch = db.query(ProductBatch).filter(ProductBatch.product_id == product.id, ProductBatch.status == "ACTIVE").first()
                if batch:
                    if batch_num == "Unknown":
                        batch_num = batch.batch_number
                    if expiry_dt == "Unknown":
                        expiry_dt = batch.expiry_date.strftime("%Y-%m-%d")

            # Phase 12E: Expiry Vision Agent Logic
            risk_level = "UNKNOWN"
            if expiry_dt != "Unknown":
                try:
                    import datetime
                    exp_date = datetime.datetime.strptime(expiry_dt, "%Y-%m-%d").date()
                    days_rem = (exp_date - datetime.date.today()).days
                    if days_rem < 0:
                        risk_level = "EXPIRED"
                        total_expired += 1
                    elif days_rem <= 7:
                        risk_level = "EMERGENCY"
                    elif days_rem <= 30:
                        risk_level = "CRITICAL"
                    elif days_rem <= 60:
                        risk_level = "HIGH"
                    elif days_rem <= 90:
                        risk_level = "MEDIUM"
                    else:
                        risk_level = "LOW"
                except Exception:
                    pass

            difference = count - db_qty
            status = "MATCH" if difference == 0 else "MISMATCH"
            if difference < 0:
                status = "LOW_DETECTION"
            elif difference > 0:
                status = "OVER_DETECTION"

            if status != "MATCH":
                total_mismatches += 1

            # Update detection record with enriched data
            new_detection.product_name = product.name
            new_detection.batch_number = batch_num
            new_detection.expiry_date = expiry_dt
            new_detection.status = status
            new_detection.risk_level = risk_level

            # Save Audit
            audit = VisionAudit(
                product_id=product_id,
                product_name=product.name,
                database_quantity=db_qty,
                detected_quantity=count,
                difference=difference,
                status=status
            )
            db.add(audit)
            
            results.append({
                "detection": new_detection,
                "audit": audit,
                "inventory_details": {
                    "category": category,
                    "supplier": supplier_name,
                    "rack_location": rack_location,
                    "current_stock": db_qty,
                    "batch": batch_num,
                    "expiry": expiry_dt,
                    "risk_level": risk_level
                },
                "debug": {
                    "yolo_label": det.get("product"),
                    "yolo_confidence": confidence,
                    "yolo_threshold": 0.25,
                    "reason": "Normal lookup executed"
                }
            })

        # Phase 12H: Shelf Audit Agent - Check for Missing Products
        total_missing = 0
        all_inventory = db.query(Inventory).all()
        for inv in all_inventory:
            if inv.product_id not in detected_product_ids and inv.quantity_on_hand > 0:
                # Missing product
                total_missing += 1
                prod = db.query(Product).filter(Product.id == inv.product_id).first()
                if prod:
                    missing_audit = VisionAudit(
                        product_id=prod.id,
                        product_name=prod.name,
                        database_quantity=inv.quantity_on_hand,
                        detected_quantity=0,
                        difference=-inv.quantity_on_hand,
                        status="MISSING"
                    )
                    db.add(missing_audit)

        # Phase 12I: Vision Analytics Insert
        from app.models.models import VisionAnalytics
        analytics = VisionAnalytics(
            total_detections=len(detections),
            total_mismatches=total_mismatches,
            total_missing_products=total_missing,
            total_expired_detected=total_expired
        )
        db.add(analytics)

        db.commit()
        return results, image_path, total_objects, unknown_objects

database_service = DatabaseService()
