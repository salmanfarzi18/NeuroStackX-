from sqlalchemy.orm import Session

class EfficiencyEngine:
    def __init__(self, db: Session):
        self.db = db

    def calculate_efficiency(self, health_data: dict, reloc_data: dict) -> float:
        inv_acc = health_data.get("inventory_accuracy", 95.0)
        pick_eff = reloc_data.get("picking_path_efficiency", 85.0)
        
        zone_util = health_data.get("zone_utilization", 75.0)
        space_eff = max(0.0, 100.0 - abs(75.0 - zone_util) * 2)
        
        vision_acc = health_data.get("vision_accuracy", 98.0)
        overall_health = health_data.get("overall_score", 90.0)
        
        eff_score = (
            (inv_acc * 0.30) +
            (pick_eff * 0.25) +
            (space_eff * 0.20) +
            (vision_acc * 0.15) +
            (overall_health * 0.10)
        )
        return round(eff_score, 1)
