from sqlalchemy.orm import Session
from app.models.models import WarehouseRack, RackProduct

class RackEngine:
    def __init__(self, db: Session):
        self.db = db

    def analyze_rack(self, rack: WarehouseRack) -> dict:
        stored = sum(item.quantity for item in rack.products)
        capacity = rack.capacity if rack.capacity > 0 else 100
        util_pct = (stored / capacity) * 100
        
        status = "HEALTHY"
        health_score = 100.0
        
        if util_pct > 100:
            status = "OVERLOADED"
            health_score = 0.0
        elif util_pct >= 96:
            status = "CRITICAL"
            health_score = 40.0
        elif util_pct >= 81:
            status = "WARNING"
            health_score = 70.0
        elif util_pct >= 41:
            status = "HEALTHY"
            health_score = 100.0
        else:
            status = "LOW UTILIZATION"
            health_score = 90.0
            
        return {
            "stored": stored,
            "utilization_percentage": round(util_pct, 1),
            "health_score": health_score,
            "status": status
        }
