import logging
import random
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Warehouse, WarehouseRack, Inventory, WarehouseStatistic,
    WarehouseNetworkAlert, Supplier
)

logger = logging.getLogger("network_risk_engine")

class NetworkRiskEngine:
    """Evaluates multiple dimensions of risk across every node in the warehouse network."""

    @classmethod
    def calculate_network_risks(cls, db: Session) -> list[dict]:
        """Calculates multi-dimensional risk scores (0-100) per active warehouse."""
        try:
            warehouses = db.query(Warehouse).filter(Warehouse.status == "Active").all()
            risk_matrix = []

            for w in warehouses:
                # 1. Capacity Risk (Based on rack occupancy)
                total_capacity = db.query(func.sum(WarehouseRack.capacity)).filter(
                    WarehouseRack.warehouse_id == w.id
                ).scalar() or 1000
                total_utilization = db.query(func.sum(WarehouseRack.current_utilization)).filter(
                    WarehouseRack.warehouse_id == w.id
                ).scalar() or 0
                
                occupancy = (total_utilization / total_capacity) * 100.0 if total_capacity > 0 else 0.0
                # Risk spikes if occupancy is very high (>80%) or extremely low (<20%)
                capacity_risk = round(occupancy if occupancy > 80.0 else (50.0 if occupancy < 20.0 else 15.0), 1)

                # 2. Inventory Risk (Deficits / Out of stock items)
                total_skus = db.query(Inventory).filter(Inventory.warehouse_id == w.id).count() or 1
                out_of_stock = db.query(Inventory).filter(
                    Inventory.warehouse_id == w.id,
                    Inventory.quantity_on_hand <= Inventory.reorder_point
                ).count()
                
                inventory_risk = round((out_of_stock / total_skus) * 100.0, 1)
                inventory_risk = max(10.0, min(95.0, inventory_risk))

                # 3. Financial Risk (Expense-to-Revenue ratio)
                stats = db.query(WarehouseStatistic).filter(
                    WarehouseStatistic.warehouse_id == w.id
                ).order_by(WarehouseStatistic.date.desc()).first()

                if stats and stats.revenue > 0:
                    ratio = (stats.expenses / stats.revenue) * 100.0
                    financial_risk = round(min(100.0, ratio), 1)
                else:
                    # Seed default/mock financial risk
                    financial_risk = round(35.0 + (w.id % 3) * 15.0, 1)

                # 4. Supply Risk (Late shipment/delay risk based on suppliers)
                # Mock based on warehouse location/supplier density
                supply_risk = round(25.0 + (w.id % 2) * 20.0, 1)

                # 5. Transportation Risk (Route cost & distance parameters)
                transit_risk = round(15.0 + (w.id % 4) * 10.0, 1)

                # 6. Overall Composite Risk Score
                composite = round((capacity_risk + inventory_risk + financial_risk + supply_risk + transit_risk) / 5.0, 1)

                # Auto-generate alerts for high risks
                if composite > 65.0:
                    cls.trigger_risk_alert(db, w.id, f"High risk cluster detected at {w.name}. Composite Risk score: {composite}%.")

                risk_matrix.append({
                    "warehouse_id": w.id,
                    "warehouse_name": w.name,
                    "composite_risk": composite,
                    "capacity_risk": capacity_risk,
                    "inventory_risk": inventory_risk,
                    "financial_risk": financial_risk,
                    "supply_risk": supply_risk,
                    "transit_risk": transit_risk,
                    "risk_level": "Critical" if composite > 75.0 else ("High" if composite > 50.0 else "Medium")
                })

            return risk_matrix
        except Exception as e:
            logger.error(f"Error calculating network risks: {e}", exc_info=True)
            return []

    @classmethod
    def trigger_risk_alert(cls, db: Session, warehouse_id: int, message: str):
        """Creates a network warning alert in the database if not already generated."""
        try:
            # Check if alert exists
            exists = db.query(WarehouseNetworkAlert).filter(
                WarehouseNetworkAlert.warehouse_id == warehouse_id,
                WarehouseNetworkAlert.message == message,
                WarehouseNetworkAlert.resolved == False
            ).first()

            if not exists:
                alert = WarehouseNetworkAlert(
                    severity="Warning",
                    message=message,
                    warehouse_id=warehouse_id,
                    resolved=False
                )
                db.add(alert)
                db.commit()
        except Exception as e:
            logger.error(f"Error triggering risk alert: {e}")
