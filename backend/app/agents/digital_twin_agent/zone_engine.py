from sqlalchemy.orm import Session
from typing import List
from app.models.models import WarehouseZone, WarehouseRack

class ZoneEngine:
    def __init__(self, db: Session):
        self.db = db

    def analyze_zones(self) -> List[dict]:
        zone_types = ["FAST_MOVING", "SLOW_MOVING", "EXPIRY", "PROMOTION", "RECEIVING", "DISPATCH"]
        results = []
        
        for z_type in zone_types:
            racks = self.db.query(WarehouseRack).filter(WarehouseRack.zone == z_type).all()
            total_capacity = sum(r.capacity for r in racks) if racks else 1000
            total_stored = sum(r.current_utilization for r in racks) if racks else 0
            
            util_pct = (total_stored / total_capacity) * 100 if total_capacity > 0 else 0.0
            avg_health = sum(r.health_score for r in racks) / len(racks) if racks else 100.0
            
            risk = "LOW"
            if util_pct >= 90:
                risk = "HIGH"
            elif util_pct >= 80:
                risk = "MEDIUM"
                
            results.append({
                "zone_name": f"{z_type.replace('_', ' ').title()} Zone",
                "zone_type": z_type,
                "capacity": total_capacity,
                "utilization": total_stored,
                "utilization_percentage": round(util_pct, 1),
                "health_score": round(avg_health, 1),
                "risk": risk
            })
            
        return results
