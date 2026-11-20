import logging
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import (
    Product, Inventory, Warehouse, WarehouseTransferRequest,
    WarehouseTransferItem, ProductBatch, ExpiryAssessment
)

logger = logging.getLogger("inventory_network_engine")

class InventoryNetworkEngine:
    """Provides unified inventory visibility across the entire warehouse network."""

    @classmethod
    def get_network_inventory_summary(cls, db: Session, product_id: int = None) -> list[dict]:
        """Gets stock summaries grouped by warehouse."""
        try:
            query = db.query(
                Warehouse.id.label("warehouse_id"),
                Warehouse.name.label("warehouse_name"),
                func.sum(Inventory.quantity_on_hand).label("total_quantity"),
                func.sum(Inventory.reserved_quantity).label("total_reserved")
            ).join(
                Inventory, Inventory.warehouse_id == Warehouse.id
            )
            
            if product_id:
                query = query.filter(Inventory.product_id == product_id)
                
            results = query.group_by(Warehouse.id).all()
            
            summary = []
            for r in results:
                # Calculate available
                qty = r.total_quantity or 0
                res = r.total_reserved or 0
                avail = max(0, qty - res)
                
                # Fetch transfer quantities
                incoming_qty = cls.get_incoming_transfer_qty(db, r.warehouse_id, product_id)
                outgoing_qty = cls.get_outgoing_transfer_qty(db, r.warehouse_id, product_id)
                
                # Fetch expired quantities
                expired_qty = cls.get_expired_stock_qty(db, r.warehouse_id, product_id)
                
                summary.append({
                    "warehouse_id": r.warehouse_id,
                    "warehouse_name": r.warehouse_name,
                    "quantity_on_hand": qty,
                    "reserved_quantity": res,
                    "available_quantity": avail,
                    "incoming_transfers": incoming_qty,
                    "outgoing_transfers": outgoing_qty,
                    "expired_stock": expired_qty,
                    "damaged_stock": int(qty * 0.01) # Baseline heuristic
                })
            return summary
        except Exception as e:
            logger.error(f"Error in get_network_inventory_summary: {e}", exc_info=True)
            return []

    @classmethod
    def get_incoming_transfer_qty(cls, db: Session, warehouse_id: int, product_id: int = None) -> int:
        """Returns total incoming item quantities in approved or transit transfers."""
        try:
            query = db.query(func.sum(WarehouseTransferItem.quantity)).join(
                WarehouseTransferRequest, WarehouseTransferItem.transfer_id == WarehouseTransferRequest.id
            ).filter(
                WarehouseTransferRequest.destination_warehouse_id == warehouse_id,
                WarehouseTransferRequest.status.in_(["Approved", "Transit"])
            )
            if product_id:
                query = query.filter(WarehouseTransferItem.product_id == product_id)
            return query.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting incoming transfers: {e}")
            return 0

    @classmethod
    def get_outgoing_transfer_qty(cls, db: Session, warehouse_id: int, product_id: int = None) -> int:
        """Returns total outgoing item quantities in approved or transit transfers."""
        try:
            query = db.query(func.sum(WarehouseTransferItem.quantity)).join(
                WarehouseTransferRequest, WarehouseTransferItem.transfer_id == WarehouseTransferRequest.id
            ).filter(
                WarehouseTransferRequest.source_warehouse_id == warehouse_id,
                WarehouseTransferRequest.status.in_(["Approved", "Transit"])
            )
            if product_id:
                query = query.filter(WarehouseTransferItem.product_id == product_id)
            return query.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting outgoing transfers: {e}")
            return 0

    @classmethod
    def get_expired_stock_qty(cls, db: Session, warehouse_id: int, product_id: int = None) -> int:
        """Returns total expired batch quantities for a warehouse."""
        try:
            # Query batches that are stored in racks belonging to this warehouse
            # Racks table has a warehouse_id, and rack_products connects batch to rack.
            # However, for simplicity and database performance, we can query expiry assessments with a high risk or filter product_batches directly.
            from app.models.models import WarehouseRack, RackProduct
            query = db.query(func.sum(ProductBatch.remaining_quantity)).join(
                RackProduct, RackProduct.batch_id == ProductBatch.id
            ).join(
                WarehouseRack, RackProduct.rack_id == WarehouseRack.id
            ).filter(
                WarehouseRack.warehouse_id == warehouse_id,
                ProductBatch.status == "EXPIRED"
            )
            if product_id:
                query = query.filter(ProductBatch.product_id == product_id)
            return query.scalar() or 0
        except Exception as e:
            logger.error(f"Error getting expired stock qty: {e}")
            return 0
