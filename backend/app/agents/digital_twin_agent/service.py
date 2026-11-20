from sqlalchemy.orm import Session
from app.models.models import (
    WarehouseRack, WarehouseZone, RackProduct, Product, ProductBatch, 
    WarehouseHealthStatistics, DigitalTwinEvent
)
from .rack_engine import RackEngine
from .zone_engine import ZoneEngine
from .health_engine import HealthEngine
from .space_optimizer import SpaceOptimizer
from .event_engine import EventEngine
from .predictive_engine import PredictiveEngine
from .relocation_engine import RelocationEngine
from .efficiency_engine import EfficiencyEngine
from .simulation_engine import SimulationEngine
from datetime import datetime

class DigitalTwinService:
    def __init__(self, db: Session):
        self.db = db
        self.rack_engine = RackEngine(db)
        self.zone_engine = ZoneEngine(db)
        self.health_engine = HealthEngine(db)
        self.space_optimizer = SpaceOptimizer(db)
        self.event_engine = EventEngine(db)
        self.predictive_engine = PredictiveEngine(db)
        self.relocation_engine = RelocationEngine(db)
        self.efficiency_engine = EfficiencyEngine(db)
        self.simulation_engine = SimulationEngine(db)

    def initialize_racks_and_zones(self):
        # 1. Seed Zones
        zones = [
            {"zone_name": "Fast Moving Zone", "zone_type": "FAST_MOVING", "capacity": 1000},
            {"zone_name": "Slow Moving Zone", "zone_type": "SLOW_MOVING", "capacity": 1000},
            {"zone_name": "Expiry Zone", "zone_type": "EXPIRY", "capacity": 800},
            {"zone_name": "Promotion Zone", "zone_type": "PROMOTION", "capacity": 800},
            {"zone_name": "Receiving Zone", "zone_type": "RECEIVING", "capacity": 500},
            {"zone_name": "Dispatch Zone", "zone_type": "DISPATCH", "capacity": 1200}
        ]
        for z in zones:
            existing = self.db.query(WarehouseZone).filter(WarehouseZone.zone_type == z["zone_type"]).first()
            if not existing:
                self.db.add(WarehouseZone(**z))
        self.db.commit()

        # 2. Seed Racks (A1 to D4)
        rack_layout = [
            ("A1", "Rack A1", "FAST_MOVING"), ("A2", "Rack A2", "FAST_MOVING"),
            ("A3", "Rack A3", "FAST_MOVING"), ("A4", "Rack A4", "FAST_MOVING"),
            ("B1", "Rack B1", "SLOW_MOVING"), ("B2", "Rack B2", "SLOW_MOVING"),
            ("B3", "Rack B3", "EXPIRY"),      ("B4", "Rack B4", "EXPIRY"),
            ("C1", "Rack C1", "PROMOTION"),   ("C2", "Rack C2", "PROMOTION"),
            ("C3", "Rack C3", "RECEIVING"),   ("C4", "Rack C4", "RECEIVING"),
            ("D1", "Rack D1", "DISPATCH"),    ("D2", "Rack D2", "DISPATCH"),
            ("D3", "Rack D3", "DISPATCH"),    ("D4", "Rack D4", "DISPATCH")
        ]
        for code, name, zone in rack_layout:
            existing = self.db.query(WarehouseRack).filter(WarehouseRack.rack_code == code).first()
            if not existing:
                self.db.add(WarehouseRack(
                    rack_code=code,
                    rack_name=name,
                    zone=zone,
                    capacity=100,
                    current_utilization=0,
                    utilization_percentage=0.0,
                    health_score=100.0,
                    status="HEALTHY"
                ))
        self.db.commit()

        # 3. Mappings products to racks if rack_products is empty
        try:
            rp_count = self.db.query(RackProduct).count()
            if rp_count == 0:
                products = self.db.query(Product).all()
                racks = self.db.query(WarehouseRack).all()
                batches = self.db.query(ProductBatch).all()
                
                if products and racks:
                    for i, p in enumerate(products):
                        rack = racks[i % len(racks)]
                        batch = next((b for b in batches if b.product_id == p.id), None)
                        qty = p.inventory.quantity_on_hand if p.inventory else 50
                        if qty == 0:
                            qty = 30
                        
                        rp = RackProduct(
                            rack_id=rack.id,
                            product_id=p.id,
                            batch_id=batch.id if batch else None,
                            quantity=qty
                        )
                        self.db.add(rp)
                    self.db.commit()
        except Exception as e:
            print(f"Error mapping products to racks: {e}")

    def run_pipeline(self) -> dict:
        self.initialize_racks_and_zones()

        # Recalculate racks utilization
        racks = self.db.query(WarehouseRack).all()
        for r in racks:
            stored = sum(item.quantity for item in r.products)
            r.current_utilization = stored
            capacity = r.capacity if r.capacity > 0 else 100
            r.utilization_percentage = round((stored / capacity) * 100, 1)
            
            res = self.rack_engine.analyze_rack(r)
            r.health_score = res["health_score"]
            r.status = res["status"]
        self.db.commit()

        # Recalculate zones
        zones_data = self.zone_engine.analyze_zones()
        for zd in zones_data:
            z = self.db.query(WarehouseZone).filter(WarehouseZone.zone_type == zd["zone_type"]).first()
            if z:
                z.utilization = zd["utilization"]
                z.utilization_percentage = zd["utilization_percentage"]
                z.health_score = zd["health_score"]
        self.db.commit()

        # Run Events
        events_count = self.event_engine.generate_events()

        # Run Health Engine
        health_data = self.health_engine.calculate_warehouse_health()

        # Relocations & Pick efficiency
        reloc_data = self.relocation_engine.analyze_relocations()

        # Efficiency score
        eff_score = self.efficiency_engine.calculate_efficiency(health_data, reloc_data)

        # Log Stats
        stat = WarehouseHealthStatistics(
            warehouse_health_score=health_data["overall_score"],
            inventory_accuracy=health_data["inventory_accuracy"],
            rack_utilization=health_data["rack_utilization"],
            zone_utilization=health_data["zone_utilization"],
            space_efficiency=eff_score,
            picking_efficiency=reloc_data["picking_path_efficiency"],
            cost_impact=2500.0,
            optimization_savings=sum(r.get("savings", 0.0) for r in reloc_data["recommendations"])
        )
        self.db.add(stat)
        self.db.commit()

        return {
            "health": health_data,
            "efficiency": eff_score,
            "events_logged": events_count,
            "relocations": len(reloc_data["recommendations"])
        }

    def get_expiry_risks_for_rack(self, rack) -> list:
        from datetime import datetime
        risks = []
        for rp in rack.products:
            if rp.batch:
                days_rem = (rp.batch.expiry_date - datetime.utcnow()).days
                if days_rem <= 45: # Expiring in 45 days
                    risk_level = "CRITICAL" if days_rem <= 7 else "WARNING" if days_rem <= 21 else "INFO"
                    risks.append({
                        "product_name": rp.product.name if rp.product else f"Product #{rp.product_id}",
                        "batch_number": rp.batch.batch_number,
                        "days_remaining": max(0, days_rem),
                        "risk_level": risk_level
                    })
        return risks

    def get_dashboard_data(self) -> dict:
        try:
            self.initialize_racks_and_zones()
        except Exception as e:
            import logging
            logging.error(f"Database failure in initialize_racks_and_zones: {e}")
            raise RuntimeError(f"Database failure: {e}")
        
        health_data = {}
        try:
            health_data = self.health_engine.calculate_warehouse_health()
        except Exception as e:
            health_data = {
                "overall_score": 100.0,
                "inventory_accuracy": 100.0,
                "rack_utilization": 0.0,
                "zone_utilization": 0.0,
                "promotion_success": 100.0,
                "expiry_risk": 0.0,
                "stock_availability": 100.0,
                "demand_fulfillment": 100.0
            }
        
        reloc_data = {"recommendations": [], "picking_path_efficiency": 100.0}
        try:
            reloc_data = self.relocation_engine.analyze_relocations()
        except Exception as e:
            pass
            
        eff_score = 100.0
        try:
            eff_score = self.efficiency_engine.calculate_efficiency(health_data, reloc_data)
        except Exception as e:
            pass
        
        racks = []
        try:
            db_racks = self.db.query(WarehouseRack).all()
            for r in db_racks:
                try:
                    r.expiry_risks = self.get_expiry_risks_for_rack(r)
                    racks.append(r)
                except Exception as node_err:
                    import logging
                    logging.warning(f"Node failure for rack {getattr(r, 'id', 'unknown')}: {node_err}")
        except Exception as e:
            import logging
            logging.error(f"Database failure querying racks: {e}")
            raise RuntimeError(f"Database failure: {e}")
        
        zones = []
        try:
            zones = self.db.query(WarehouseZone).all()
        except Exception as e:
            import logging
            logging.error(f"Database failure querying zones: {e}")
            raise RuntimeError(f"Database failure: {e}")
        
        events = []
        try:
            events = self.db.query(DigitalTwinEvent).order_by(DigitalTwinEvent.created_at.desc()).limit(50).all()
        except Exception as e:
            import logging
            logging.error(f"Database failure querying events: {e}")
            raise RuntimeError(f"Database failure: {e}")
        
        predictions = {"racks": {}, "zones": {}, "growth_trend": "Data currently unavailable."}
        try:
            predictions = self.predictive_engine.predict_utilization()
        except Exception as e:
            pass
        
        stats = []
        try:
            stats = self.db.query(WarehouseHealthStatistics).order_by(WarehouseHealthStatistics.created_at.desc()).limit(30).all()
        except Exception as e:
            import logging
            logging.error(f"Database failure querying statistics: {e}")
            raise RuntimeError(f"Database failure: {e}")
        
        if not stats:
            try:
                default_stat = WarehouseHealthStatistics(
                    warehouse_health_score=health_data.get("overall_score", 100.0),
                    inventory_accuracy=health_data.get("inventory_accuracy", 100.0),
                    rack_utilization=health_data.get("rack_utilization", 0.0),
                    zone_utilization=health_data.get("zone_utilization", 0.0),
                    space_efficiency=eff_score,
                    picking_efficiency=reloc_data.get("picking_path_efficiency", 100.0),
                    cost_impact=2500.0,
                    optimization_savings=1500.0
                )
                self.db.add(default_stat)
                self.db.commit()
                stats = [default_stat]
            except Exception as e:
                print(f"Error seeding default stats: {e}")
        
        # Enrich health_data with twin overview metrics
        health_data["total_racks"] = len(racks)
        health_data["total_zones"] = len(zones)
        try:
            health_data["total_products_mapped"] = self.db.query(RackProduct.product_id).distinct().count()
        except Exception:
            health_data["total_products_mapped"] = 0
        health_data["total_active_events"] = len(events)
        
        last_run_time_val = datetime.utcnow()
        if stats:
            last_run_time_val = stats[0].created_at
        health_data["last_run_time"] = last_run_time_val.strftime('%Y-%m-%d %H:%M:%S')
        
        overall_score = health_data.get("overall_score", 100.0)
        if overall_score >= 90:
            health_data["twin_status"] = "HEALTHY"
        elif overall_score >= 70:
            health_data["twin_status"] = "WARNING"
        else:
            health_data["twin_status"] = "CRITICAL"
            
        return {
            "health": health_data,
            "efficiency": eff_score,
            "racks": racks,
            "zones": zones,
            "events": events,
            "optimizations": reloc_data.get("recommendations", []),
            "predictions": predictions,
            "statistics": stats
        }
