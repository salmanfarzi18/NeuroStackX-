import logging
from sqlalchemy.orm import Session
from app.models.models import (
    Product, Inventory, Warehouse, WarehouseRoute
)

logger = logging.getLogger("transfer_optimization_engine")

class TransferOptimizationEngine:
    """Calculates shipping parameters, optimal route, and recommends the best source warehouse."""

    @classmethod
    def get_optimal_source(cls, db: Session, dest_warehouse_id: int, product_id: int, quantity: int, urgency: str = "Medium") -> dict:
        """Finds the best source warehouse to fulfill a product deficit at the destination."""
        try:
            # Query all active warehouses containing the product on hand (excluding destination)
            stocks = db.query(
                Inventory.warehouse_id,
                Inventory.quantity_on_hand,
                Inventory.reserved_quantity,
                Warehouse.name.label("warehouse_name")
            ).join(
                Warehouse, Inventory.warehouse_id == Warehouse.id
            ).filter(
                Inventory.product_id == product_id,
                Inventory.warehouse_id != dest_warehouse_id,
                Warehouse.status == "Active"
            ).all()

            candidates = []
            for s in stocks:
                available = max(0, (s.quantity_on_hand or 0) - (s.reserved_quantity or 0))
                if available >= quantity:
                    # Find route parameters
                    route = db.query(WarehouseRoute).filter(
                        WarehouseRoute.source_warehouse_id == s.warehouse_id,
                        WarehouseRoute.destination_warehouse_id == dest_warehouse_id
                    ).first()

                    distance = route.distance_km if route else 9999.0
                    hours = route.estimated_hours if route else 999.0
                    cost = route.transit_cost if route else 9999.0

                    candidates.append({
                        "source_warehouse_id": s.warehouse_id,
                        "source_warehouse_name": s.warehouse_name,
                        "available_quantity": available,
                        "distance_km": distance,
                        "estimated_hours": hours,
                        "shipping_cost": cost
                    })

            if not candidates:
                return {"status": "error", "message": "No single warehouse has enough available stock to fulfill this request."}

            # Scoring algorithm:
            # - If Urgency is High/Critical, prioritize shortest transit time (estimated_hours).
            # - If Urgency is Low, prioritize lowest shipping cost.
            # - Else, prioritize a balanced score (distance * cost).
            if urgency.lower() in ["high", "critical"]:
                candidates.sort(key=lambda x: x["estimated_hours"])
            elif urgency.lower() == "low":
                candidates.sort(key=lambda x: x["shipping_cost"])
            else:
                # Balanced score
                candidates.sort(key=lambda x: (x["shipping_cost"] * 0.6 + x["distance_km"] * 0.4))

            best_candidate = candidates[0]
            return {
                "status": "success",
                "recommended_source_warehouse_id": best_candidate["source_warehouse_id"],
                "recommended_source_warehouse_name": best_candidate["source_warehouse_name"],
                "distance_km": best_candidate["distance_km"],
                "estimated_hours": best_candidate["estimated_hours"],
                "shipping_cost": round(best_candidate["shipping_cost"], 2),
                "all_options": candidates
            }

        except Exception as e:
            logger.error(f"Error in get_optimal_source: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
