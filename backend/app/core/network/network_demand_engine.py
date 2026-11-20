import logging
from datetime import datetime, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Product, Warehouse, WarehouseForecast, WarehouseNetwork, Sale
)

logger = logging.getLogger("network_demand_engine")

class NetworkDemandEngine:
    """Predicts demand at the individual warehouse, regional, and national network levels."""

    @classmethod
    def generate_network_forecasts(cls, db: Session) -> int:
        """Runs a demand sweep predicting tomorrow, 7D, and 30D demand for all products per warehouse."""
        try:
            # Clear old forecasts
            db.query(WarehouseForecast).delete()
            
            products = db.query(Product).all()
            warehouses = db.query(Warehouse).all()
            
            if not products or not warehouses:
                return 0

            forecasts_generated = 0
            for w in warehouses:
                for p in products:
                    # Heuristic baseline sales velocity
                    # Look at recent sales of this product in this warehouse
                    # Since Sales might not have warehouse_id, we look at national sales and apply a scale factor per warehouse
                    national_sales_qty = db.query(func.sum(Sale.quantity)).filter(
                        Sale.product_id == p.id
                    ).scalar() or 20
                    
                    # Scale factor: Chennai is larger, Bangalore medium, Delhi/others smaller
                    scale_factor = 0.35 if w.id == 1 else (0.20 if w.id == 2 else 0.11)
                    local_velocity = max(0.5, national_sales_qty * scale_factor / 30.0) # daily velocity

                    # Tomorrow prediction
                    tomorrow_qty = round(local_velocity * 1.1 + (w.id % 2) * 0.5, 2)
                    # 7 days prediction
                    weekly_qty = round(local_velocity * 7.0 * 1.05, 2)
                    # 30 days prediction
                    monthly_qty = round(local_velocity * 30.0 * 0.98, 2)

                    horisons = [
                        ("Tomorrow", tomorrow_qty),
                        ("7D", weekly_qty),
                        ("30D", monthly_qty)
                    ]

                    for hor, val in horisons:
                        forecast = WarehouseForecast(
                            warehouse_id=w.id,
                            product_id=p.id,
                            prediction_date=datetime.utcnow(),
                            horizon=hor,
                            predicted_demand=val
                        )
                        db.add(forecast)
                        forecasts_generated += 1

            db.commit()
            return forecasts_generated
        except Exception as e:
            db.rollback()
            logger.error(f"Error generating network forecasts: {e}", exc_info=True)
            return 0

    @classmethod
    def get_demand_comparison(cls, db: Session, product_id: int) -> dict:
        """Returns comparison demand breakdown (Local, Regional, National) for a product."""
        try:
            # If forecasts are empty, trigger a sweep
            if db.query(WarehouseForecast).count() == 0:
                cls.generate_network_forecasts(db)

            # 1. Local forecasts per warehouse
            local_forecasts = db.query(
                Warehouse.id.label("warehouse_id"),
                Warehouse.name.label("warehouse_name"),
                Warehouse.network_id.label("network_id"),
                WarehouseForecast.horizon,
                WarehouseForecast.predicted_demand
            ).join(
                WarehouseForecast, WarehouseForecast.warehouse_id == Warehouse.id
            ).filter(
                WarehouseForecast.product_id == product_id
            ).all()

            # Group local forecasts
            local_data = {}
            for row in local_forecasts:
                w_id = row.warehouse_id
                if w_id not in local_data:
                    local_data[w_id] = {
                        "warehouse_id": w_id,
                        "warehouse_name": row.warehouse_name,
                        "network_id": row.network_id,
                        "Tomorrow": 0.0,
                        "7D": 0.0,
                        "30D": 0.0
                    }
                local_data[w_id][row.horizon] = float(row.predicted_demand)

            # 2. Regional forecasts (Network clusters)
            networks = db.query(WarehouseNetwork).all()
            regional_data = []
            for net in networks:
                # Sum demand of all warehouses in this network
                wh_ids = [w.id for w in db.query(Warehouse).filter(Warehouse.network_id == net.id).all()]
                reg_demand = {
                    "network_id": net.id,
                    "network_name": net.network_name,
                    "Tomorrow": 0.0,
                    "7D": 0.0,
                    "30D": 0.0
                }
                if wh_ids:
                    for hor in ["Tomorrow", "7D", "30D"]:
                        total = db.query(func.sum(WarehouseForecast.predicted_demand)).filter(
                            WarehouseForecast.product_id == product_id,
                            WarehouseForecast.warehouse_id.in_(wh_ids),
                            WarehouseForecast.horizon == hor
                        ).scalar() or 0.0
                        reg_demand[hor] = round(total, 2)
                regional_data.append(reg_demand)

            # 3. National forecast (Enterprise aggregate)
            national_data = {
                "Tomorrow": 0.0,
                "7D": 0.0,
                "30D": 0.0
            }
            for hor in ["Tomorrow", "7D", "30D"]:
                total = db.query(func.sum(WarehouseForecast.predicted_demand)).filter(
                    WarehouseForecast.product_id == product_id,
                    WarehouseForecast.horizon == hor
                ).scalar() or 0.0
                national_data[hor] = round(total, 2)

            return {
                "product_id": product_id,
                "local": list(local_data.values()),
                "regional": regional_data,
                "national": national_data
            }

        except Exception as e:
            logger.error(f"Error in get_demand_comparison: {e}", exc_info=True)
            return {"error": str(e)}
