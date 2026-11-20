from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import VisionDetection, VisionAudit

class AuditService:
    def get_statistics(self, db: Session):
        total_detections = db.query(VisionDetection).count()
        products_detected = db.query(func.sum(VisionDetection.detected_count)).scalar() or 0
        inventory_matches = db.query(VisionAudit).filter(VisionAudit.status == "MATCH").count()
        inventory_mismatches = db.query(VisionAudit).filter(VisionAudit.status != "MATCH").count()
        
        # Calculate accuracy based on matches vs total audits
        total_audits = db.query(VisionAudit).count()
        detection_accuracy = (inventory_matches / total_audits) * 100 if total_audits > 0 else 100.0

        # Mismatch Trends
        mismatch_trends = []
        
        # We can just return empty arrays for trends for now or populate some dummy
        return {
            "total_detections": total_detections,
            "products_detected": int(products_detected),
            "inventory_matches": inventory_matches,
            "inventory_mismatches": inventory_mismatches,
            "detection_accuracy": detection_accuracy,
            "detection_trends": [],
            "product_frequency": [],
            "mismatch_trends": []
        }

    def get_recent_detections(self, db: Session, limit: int = 10):
        return db.query(VisionDetection).order_by(VisionDetection.detected_at.desc()).limit(limit).all()

    def get_recent_audits(self, db: Session, limit: int = 10):
        return db.query(VisionAudit).order_by(VisionAudit.created_at.desc()).limit(limit).all()

audit_service = AuditService()
