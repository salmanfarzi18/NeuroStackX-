from sqlalchemy.orm import Session
from app.models.models import (
    WarehouseRack, WarehouseZone, VisionAudit, ExpiryAssessment, 
    Recommendation, ProductBatch, PromotionCampaign
)
from datetime import datetime

class HealthEngine:
    def __init__(self, db: Session):
        self.db = db

    def calculate_warehouse_health(self) -> dict:
        now = datetime.utcnow()
        
        # 1. Inventory Accuracy
        audits = self.db.query(VisionAudit).all()
        matches = sum(1 for a in audits if a.status == "MATCH")
        total_audits = len(audits) if audits else 1
        inv_accuracy = (matches / total_audits) * 100
        
        # 2. Vision Accuracy
        mismatches_count = self.db.query(VisionAudit).filter(VisionAudit.status == "MISMATCH").count()
        vision_acc = max(0.0, 100.0 - (mismatches_count * 10))
        
        # 3. Rack Utilization
        racks = self.db.query(WarehouseRack).all()
        if racks:
            rack_health_sum = sum(r.health_score for r in racks)
            rack_util = rack_health_sum / len(racks)
        else:
            rack_util = 95.0
            
        # 4. Zone Utilization
        from .zone_engine import ZoneEngine
        ze = ZoneEngine(self.db)
        zones_data = ze.analyze_zones()
        zone_util = sum(z["health_score"] for z in zones_data) / len(zones_data) if zones_data else 100.0
        
        # 5. Promotion Success
        campaigns = self.db.query(PromotionCampaign).all()
        active_campaigns = [c for c in campaigns if c.status == "ACTIVE"]
        promo_success = sum(c.campaign_effectiveness for c in active_campaigns if c.campaign_effectiveness is not None) / len(active_campaigns) if active_campaigns else 90.0
        
        # 6. Expiry Risk
        expired_count = self.db.query(ProductBatch).filter(ProductBatch.expiry_date <= now, ProductBatch.quantity > 0).count()
        near_expiry_count = self.db.query(ExpiryAssessment).filter(ExpiryAssessment.risk_level == "CRITICAL", ExpiryAssessment.status == "ACTIVE").count()
        expiry_risk = max(0.0, 100.0 - (expired_count * 15) - (near_expiry_count * 5))
        
        # 7. Stock Availability
        from app.models.models import Inventory
        low_stock = self.db.query(Inventory).filter(Inventory.quantity_on_hand <= Inventory.reorder_point).count()
        stock_avail = max(0.0, 100.0 - (low_stock * 5))
        
        # 8. Demand Fulfillment
        stockouts = self.db.query(Inventory).filter(Inventory.quantity_on_hand == 0).count()
        demand_fulfill = max(0.0, 100.0 - (stockouts * 15))
        
        # Weighted aggregate
        overall = (
            (inv_accuracy * 0.15) +
            (vision_acc * 0.15) +
            (rack_util * 0.15) +
            (zone_util * 0.10) +
            (promo_success * 0.10) +
            (expiry_risk * 0.15) +
            (stock_avail * 0.10) +
            (demand_fulfill * 0.10)
        )
        overall = round(overall, 1)
        
        level = "EXCELLENT"
        if overall < 50:
            level = "CRITICAL"
        elif overall < 75:
            level = "WARNING"
        elif overall < 90:
            level = "GOOD"
            
        return {
            "overall_score": overall,
            "level": level,
            "inventory_accuracy": round(inv_accuracy, 1),
            "vision_accuracy": round(vision_acc, 1),
            "rack_utilization": round(rack_util, 1),
            "zone_utilization": round(zone_util, 1),
            "promotion_success": round(promo_success, 1),
            "expiry_risk": round(expiry_risk, 1),
            "stock_availability": round(stock_avail, 1),
            "demand_fulfillment": round(demand_fulfill, 1)
        }
