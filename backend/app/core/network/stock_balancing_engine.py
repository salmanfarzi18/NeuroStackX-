import logging
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Product, Inventory, Warehouse, WarehouseTransferRequest,
    WarehouseTransferItem, WarehouseRoute
)
from app.core.network.inventory_network_engine import InventoryNetworkEngine

logger = logging.getLogger("stock_balancing_engine")

class StockBalancingEngine:
    """Identifies inventory imbalances across the network and generates transfer recommendations."""

    @classmethod
    def analyze_imbalances(cls, db: Session) -> list[dict]:
        """Scans the database for products with unequal stock levels and outputs transfer recommendations."""
        try:
            products = db.query(Product).all()
            warehouses = db.query(Warehouse).filter(Warehouse.status == "Active").all()
            
            if not products or len(warehouses) < 2:
                return []

            recommendations = []

            for p in products:
                # Get current inventory status for all warehouses for this product
                stock_status = db.query(
                    Inventory.warehouse_id,
                    Inventory.quantity_on_hand,
                    Inventory.reorder_point
                ).filter(
                    Inventory.product_id == p.id
                ).all()

                if not stock_status:
                    continue

                # Identify surplus and deficit nodes
                surpluses = []
                deficits = []
                
                stock_map = {s.warehouse_id: s for s in stock_status}
                
                # If a warehouse has no inventory row for this product, treat it as 0 quantity on hand
                for w in warehouses:
                    if w.id not in stock_map:
                        deficits.append({
                            "warehouse_id": w.id,
                            "warehouse_name": w.name,
                            "qty": 0,
                            "deficit_qty": 50 # Standard restock target
                        })
                    else:
                        s = stock_map[w.id]
                        reorder = s.reorder_point or 10
                        qty = s.quantity_on_hand or 0
                        
                        if qty < reorder:
                            deficits.append({
                                "warehouse_id": w.id,
                                "warehouse_name": w.name,
                                "qty": qty,
                                "deficit_qty": reorder - qty + 20 # fill up to reorder + buffer
                            })
                        elif qty > reorder * 2.5: # Simple surplus threshold
                            surpluses.append({
                                "warehouse_id": w.id,
                                "warehouse_name": w.name,
                                "qty": qty,
                                "surplus_qty": qty - (reorder * 1.5) # spare amount
                            })

                # Match surpluses to deficits
                for d in deficits:
                    for s in surpluses:
                        if s["surplus_qty"] <= 0:
                            continue
                        
                        # Calculate transfer quantity
                        transfer_qty = int(min(d["deficit_qty"], s["surplus_qty"]))
                        
                        if transfer_qty >= 5: # Transfer threshold
                            # Find route details
                            route = db.query(WarehouseRoute).filter(
                                WarehouseRoute.source_warehouse_id == s["warehouse_id"],
                                WarehouseRoute.destination_warehouse_id == d["warehouse_id"]
                            ).first()
                            
                            distance = route.distance_km if route else 100.0
                            hours = route.estimated_hours if route else 2.0
                            cost = route.transit_cost if route else 150.0
                            
                            recommendations.append({
                                "product_id": p.id,
                                "product_name": p.name,
                                "product_sku": p.sku,
                                "source_warehouse_id": s["warehouse_id"],
                                "source_warehouse_name": s["warehouse_name"],
                                "destination_warehouse_id": d["warehouse_id"],
                                "destination_warehouse_name": d["warehouse_name"],
                                "quantity": transfer_qty,
                                "urgency": "High" if d["qty"] == 0 else "Medium",
                                "distance_km": distance,
                                "estimated_hours": hours,
                                "shipping_cost": round(cost, 2),
                                "reason": f"Deficit at {d['warehouse_name']} ({d['qty']} units) met by surplus at {s['warehouse_name']} ({s['qty']} units)"
                            })
                            
                            # Reduce surplus and deficit tracking
                            s["surplus_qty"] -= transfer_qty
                            d["deficit_qty"] -= transfer_qty
                            
                            if d["deficit_qty"] <= 0:
                                break

            return recommendations
        except Exception as e:
            logger.error(f"Error in analyze_imbalances: {e}", exc_info=True)
            return []

    @classmethod
    def execute_automatic_balancing(cls, db: Session, approved_by: str = "Executive AI") -> int:
        """Runs stock balancing and automatically creates approved transfer requests."""
        try:
            recs = cls.analyze_imbalances(db)
            created_count = 0
            
            for r in recs:
                # Create transfer request
                transfer = WarehouseTransferRequest(
                    source_warehouse_id=r["source_warehouse_id"],
                    destination_warehouse_id=r["destination_warehouse_id"],
                    status="Approved", # Auto approved
                    requested_by="Stock Balancing Engine",
                    approved_by=approved_by,
                    urgency=r["urgency"],
                    shipping_cost=r["shipping_cost"],
                    estimated_hours=r["estimated_hours"],
                    distance_km=r["distance_km"]
                )
                db.add(transfer)
                db.flush()
                
                # Create line item
                item = WarehouseTransferItem(
                    transfer_id=transfer.id,
                    product_id=r["product_id"],
                    quantity=r["quantity"],
                    status="Pending"
                )
                db.add(item)
                
                # Adjust inventory reserved_quantity at source to prevent double selling
                inv_source = db.query(Inventory).filter(
                    Inventory.product_id == r["product_id"],
                    Inventory.warehouse_id == r["source_warehouse_id"]
                ).first()
                if inv_source:
                    inv_source.reserved_quantity = (inv_source.reserved_quantity or 0) + r["quantity"]
                
                created_count += 1
                
            db.commit()
            return created_count
        except Exception as e:
            db.rollback()
            logger.error(f"Error executing automatic balancing: {e}", exc_info=True)
            return 0
