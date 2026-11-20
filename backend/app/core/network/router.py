import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.models import models
from app.core.network.inventory_network_engine import InventoryNetworkEngine
from app.core.network.stock_balancing_engine import StockBalancingEngine
from app.core.network.transfer_optimization_engine import TransferOptimizationEngine
from app.core.network.network_demand_engine import NetworkDemandEngine
from app.core.network.network_optimizer import NetworkOptimizer
from app.core.network.network_risk_engine import NetworkRiskEngine

logger = logging.getLogger("network_router")

router = APIRouter(prefix="/api/network", tags=["Multi-Warehouse Network Intelligence"])

# Pydantic schemas
class TransferItemSchema(BaseModel):
    product_id: int
    quantity: int

class CreateTransferRequestSchema(BaseModel):
    source_warehouse_id: Optional[int] = None
    destination_warehouse_id: int
    product_id: int
    quantity: int
    requested_by: str
    urgency: Optional[str] = "Medium"

class UpdateTransferStatusSchema(BaseModel):
    status: str # Approved, Transit, Completed, Cancelled
    approved_by: Optional[str] = None


@router.get("/dashboard")
def get_network_dashboard(db: Session = Depends(get_db)):
    """Exposes aggregate network counters and warehouse list."""
    try:
        warehouses = db.query(models.Warehouse).all()
        total_stock = db.query(func.sum(models.Inventory.quantity_on_hand)).scalar() or 0
        active_transfers = db.query(models.WarehouseTransferRequest).filter(
            models.WarehouseTransferRequest.status.in_(["Pending_Approval", "Approved", "Transit"])
        ).count()
        
        # Calculate avg capacity utilization
        racks = db.query(models.WarehouseRack).all()
        total_cap = sum(r.capacity for r in racks) if racks else 1000
        total_util = sum(r.current_utilization for r in racks) if racks else 0
        avg_occupancy = round((total_util / total_cap) * 100.0, 1) if total_cap > 0 else 0.0

        # Overall network health
        alerts_count = db.query(models.WarehouseNetworkAlert).filter(
            models.WarehouseNetworkAlert.resolved == False
        ).count()
        network_health = max(10.0, 100.0 - alerts_count * 10.0)

        # Build list of warehouse summaries
        wh_summaries = []
        for w in warehouses:
            stock_summary = InventoryNetworkEngine.get_network_inventory_summary(db, product_id=None)
            ws = next((x for x in stock_summary if x["warehouse_id"] == w.id), {
                "quantity_on_hand": 0, "available_quantity": 0, "incoming_transfers": 0, "outgoing_transfers": 0
            })
            
            # Fetch health score
            health_row = db.query(models.WarehouseHealth).filter(
                models.WarehouseHealth.warehouse_id == w.id
            ).order_by(models.WarehouseHealth.date.desc()).first()
            health_score = health_row.overall_health_score if health_row else 100.0

            wh_summaries.append({
                "id": w.id,
                "name": w.name,
                "location": w.location,
                "status": w.status,
                "latitude": w.latitude,
                "longitude": w.longitude,
                "stock_qty": ws["quantity_on_hand"],
                "available_qty": ws["available_quantity"],
                "incoming_transfers": ws["incoming_transfers"],
                "outgoing_transfers": ws["outgoing_transfers"],
                "health_score": health_score
            })

        return {
            "network_health_score": network_health,
            "total_network_stock": total_stock,
            "active_transfers_count": active_transfers,
            "average_occupancy_percentage": avg_occupancy,
            "warehouses": wh_summaries
        }
    except Exception as e:
        logger.error(f"Error in get_network_dashboard: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/warehouses")
def list_warehouses(db: Session = Depends(get_db)):
    """Lists all warehouses in the enterprise network."""
    try:
        return db.query(models.Warehouse).all()
    except Exception as e:
        logger.error(f"Error listing warehouses: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/transfers")
def list_transfers(db: Session = Depends(get_db)):
    """Lists all cross-warehouse inventory transfer requests."""
    try:
        transfers = db.query(models.WarehouseTransferRequest).order_by(
            models.WarehouseTransferRequest.created_at.desc()
        ).all()
        
        result = []
        for t in transfers:
            items_list = []
            for item in t.items:
                items_list.append({
                    "id": item.id,
                    "product_id": item.product_id,
                    "product_name": item.product.name,
                    "product_sku": item.product.sku,
                    "quantity": item.quantity,
                    "status": item.status
                })
            
            result.append({
                "id": t.id,
                "source_warehouse_id": t.source_warehouse_id,
                "source_warehouse_name": t.source_warehouse.name,
                "destination_warehouse_id": t.destination_warehouse_id,
                "destination_warehouse_name": t.destination_warehouse.name,
                "status": t.status,
                "urgency": t.urgency,
                "requested_by": t.requested_by,
                "approved_by": t.approved_by,
                "shipping_cost": t.shipping_cost,
                "estimated_hours": t.estimated_hours,
                "distance_km": t.distance_km,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "items": items_list
            })
        return result
    except Exception as e:
        logger.error(f"Error listing transfers: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transfer")
def create_transfer(payload: CreateTransferRequestSchema, db: Session = Depends(get_db)):
    """Creates a stock transfer request. If source_warehouse_id is omitted, auto-optimizes source selection."""
    try:
        source_id = payload.source_warehouse_id
        distance = 150.0
        hours = 3.0
        cost = 225.0

        # Auto-detect optimal source if not provided
        if not source_id:
            opt = TransferOptimizationEngine.get_optimal_source(
                db, payload.destination_warehouse_id, payload.product_id, payload.quantity, payload.urgency
            )
            if opt["status"] == "error":
                raise HTTPException(status_code=400, detail=opt["message"])
            source_id = opt["recommended_source_warehouse_id"]
            distance = opt["distance_km"]
            hours = opt["estimated_hours"]
            cost = opt["shipping_cost"]
        else:
            # Query route parameters manually
            route = db.query(models.WarehouseRoute).filter(
                models.WarehouseRoute.source_warehouse_id == source_id,
                models.WarehouseRoute.destination_warehouse_id == payload.destination_warehouse_id
            ).first()
            if route:
                distance = route.distance_km
                hours = route.estimated_hours
                cost = route.transit_cost

        # Create request
        transfer = models.WarehouseTransferRequest(
            source_warehouse_id=source_id,
            destination_warehouse_id=payload.destination_warehouse_id,
            status="Pending_Approval",
            requested_by=payload.requested_by,
            urgency=payload.urgency,
            shipping_cost=cost,
            estimated_hours=hours,
            distance_km=distance
        )
        db.add(transfer)
        db.flush()

        # Add item
        item = models.WarehouseTransferItem(
            transfer_id=transfer.id,
            product_id=payload.product_id,
            quantity=payload.quantity,
            status="Pending"
        )
        db.add(item)
        db.commit()

        # Log network event
        event = models.WarehouseNetworkEvent(
            event_type="Transfer Created",
            description=f"Transfer #{transfer.id} requested: {payload.quantity} units of product ID {payload.product_id} from {transfer.source_warehouse_id} to {transfer.destination_warehouse_id}.",
            source_warehouse_id=source_id,
            target_warehouse_id=payload.destination_warehouse_id
        )
        db.add(event)
        db.commit()

        return {"message": "Transfer request created successfully.", "transfer_id": transfer.id}
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating transfer: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/transfer/{id}")
def update_transfer_status(id: int, payload: UpdateTransferStatusSchema, db: Session = Depends(get_db)):
    """Updates status and executes database allocation updates (transit / completed)."""
    try:
        transfer = db.query(models.WarehouseTransferRequest).filter(models.WarehouseTransferRequest.id == id).first()
        if not transfer:
            raise HTTPException(status_code=404, detail="Transfer request not found.")

        old_status = transfer.status
        new_status = payload.status

        if old_status == new_status:
            return {"message": "Status is already the same."}

        transfer.status = new_status
        if payload.approved_by:
            transfer.approved_by = payload.approved_by

        # Inventory Adjustment Logic
        for item in transfer.items:
            # Source inventory
            inv_source = db.query(models.Inventory).filter(
                models.Inventory.product_id == item.product_id,
                models.Inventory.warehouse_id == transfer.source_warehouse_id
            ).first()

            # Destination inventory
            inv_dest = db.query(models.Inventory).filter(
                models.Inventory.product_id == item.product_id,
                models.Inventory.warehouse_id == transfer.destination_warehouse_id
            ).first()

            if not inv_dest:
                # Create default inventory row for destination
                inv_dest = models.Inventory(
                    product_id=item.product_id,
                    warehouse_id=transfer.destination_warehouse_id,
                    quantity_on_hand=0,
                    reserved_quantity=0,
                    reorder_point=10
                )
                db.add(inv_dest)
                db.flush()

            if new_status == "Transit":
                # Reduce stock physically available at source, place into transit
                if inv_source:
                    inv_source.quantity_on_hand = max(0, inv_source.quantity_on_hand - item.quantity)
                    # Deduct from reserved as it is now in transit
                    inv_source.reserved_quantity = max(0, (inv_source.reserved_quantity or 0) - item.quantity)
                item.status = "Shipped"

            elif new_status == "Completed":
                # Add stock physically to destination
                inv_dest.quantity_on_hand += item.quantity
                
                # If it went straight from Approved to Completed (skipping Transit)
                if old_status != "Transit" and inv_source:
                    inv_source.quantity_on_hand = max(0, inv_source.quantity_on_hand - item.quantity)
                    inv_source.reserved_quantity = max(0, (inv_source.reserved_quantity or 0) - item.quantity)

                item.status = "Received"

            elif new_status == "Cancelled":
                # Release reservations
                if old_status != "Transit" and inv_source:
                    inv_source.reserved_quantity = max(0, (inv_source.reserved_quantity or 0) - item.quantity)

        # Log network event
        event = models.WarehouseNetworkEvent(
            event_type=f"Transfer {new_status}",
            description=f"Transfer #{transfer.id} status changed from {old_status} to {new_status}.",
            source_warehouse_id=transfer.source_warehouse_id,
            target_warehouse_id=transfer.destination_warehouse_id
        )
        db.add(event)
        db.commit()

        return {"message": f"Transfer status updated to {new_status}."}
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating transfer status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics")
def get_network_statistics(db: Session = Depends(get_db)):
    """Returns network-level and warehouse-level financial and operational statistics."""
    try:
        warehouses = db.query(models.Warehouse).all()
        stats_list = []
        
        for w in warehouses:
            # Fetch latest stats
            stats = db.query(models.WarehouseStatistic).filter(
                models.WarehouseStatistic.warehouse_id == w.id
            ).order_by(models.WarehouseStatistic.date.desc()).first()

            if not stats:
                # Seed mock baseline stats for this warehouse
                stats = models.WarehouseStatistic(
                    warehouse_id=w.id,
                    revenue=float(50000 + (w.id % 3) * 20000 + random_delta()),
                    expenses=float(30000 + (w.id % 2) * 10000),
                    efficiency_score=float(80.0 + (w.id % 4) * 4.5),
                    worker_productivity=float(85.0 + (w.id % 3) * 5.0)
                )
                db.add(stats)
                db.commit()
                db.refresh(stats)

            stats_list.append({
                "warehouse_id": w.id,
                "warehouse_name": w.name,
                "revenue": stats.revenue,
                "expenses": stats.expenses,
                "efficiency_score": stats.efficiency_score,
                "worker_productivity": stats.worker_productivity
            })

        return stats_list
    except Exception as e:
        logger.error(f"Error fetching network statistics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/optimization")
def run_network_optimization(db: Session = Depends(get_db)):
    """Triggers the Network Optimizer and returns allocation recommendations."""
    try:
        return NetworkOptimizer.optimize_network(db)
    except Exception as e:
        logger.error(f"Error running network optimization: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/risk")
def get_network_risk_matrix(db: Session = Depends(get_db)):
    """Returns multi-dimensional risk scores (0-100) per active warehouse."""
    try:
        return NetworkRiskEngine.calculate_network_risks(db)
    except Exception as e:
        logger.error(f"Error fetching network risk matrix: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance")
def get_network_performance(db: Session = Depends(get_db)):
    """Compiles warehouse performance ranks (KPI metrics)."""
    try:
        warehouses = db.query(models.Warehouse).all()
        perf_list = []
        for w in warehouses:
            perf = db.query(models.WarehousePerformance).filter(
                models.WarehousePerformance.warehouse_id == w.id
            ).order_by(models.WarehousePerformance.date.desc()).first()

            if not perf:
                perf = models.WarehousePerformance(
                    warehouse_id=w.id,
                    kpi_score=float(85.0 + (w.id % 3) * 4.5),
                    accuracy_rate=float(90.0 + (w.id % 2) * 5.0),
                    delivery_rate=float(88.0 + (w.id % 4) * 3.0)
                )
                db.add(perf)
                db.commit()
                db.refresh(perf)

            perf_list.append({
                "warehouse_id": w.id,
                "warehouse_name": w.name,
                "kpi_score": perf.kpi_score,
                "accuracy_rate": perf.accuracy_rate,
                "delivery_rate": perf.delivery_rate
            })
        
        perf_list.sort(key=lambda x: x["kpi_score"], reverse=True)
        return perf_list
    except Exception as e:
        logger.error(f"Error compiling performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
def get_network_health(db: Session = Depends(get_db)):
    """Exposes health metrics for each warehouse."""
    try:
        warehouses = db.query(models.Warehouse).all()
        health_list = []
        for w in warehouses:
            h = db.query(models.WarehouseHealth).filter(
                models.WarehouseHealth.warehouse_id == w.id
            ).order_by(models.WarehouseHealth.date.desc()).first()

            if not h:
                h = models.WarehouseHealth(
                    warehouse_id=w.id,
                    overall_health_score=float(92.0 + (w.id % 2) * 4.0),
                    inventory_score=float(95.0 - (w.id % 3) * 2.0),
                    expiry_score=float(90.0 + (w.id % 4) * 2.5),
                    promotion_score=float(94.0 - (w.id % 2) * 3.0),
                    vision_score=float(91.0 + (w.id % 3) * 3.5),
                    iot_score=float(93.0)
                )
                db.add(h)
                db.commit()
                db.refresh(h)

            health_list.append({
                "warehouse_id": w.id,
                "warehouse_name": w.name,
                "overall_health_score": h.overall_health_score,
                "inventory_score": h.inventory_score,
                "expiry_score": h.expiry_score,
                "promotion_score": h.promotion_score,
                "vision_score": h.vision_score,
                "iot_score": h.iot_score
            })
        return health_list
    except Exception as e:
        logger.error(f"Error fetching network health: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper
def random_delta():
    import random
    return random.uniform(-1000.0, 1000.0)
