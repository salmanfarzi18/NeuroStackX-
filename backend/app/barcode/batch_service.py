from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import HTTPException
import logging

from app.models.models import ProductBatch, InventoryRegistrationLog, Inventory, Product, Supplier
from .schemas import BatchRegistrationRequest

logger = logging.getLogger(__name__)

def calculate_status(expiry_date: datetime) -> str:
    from datetime import timezone
    now = datetime.utcnow()
    if expiry_date.tzinfo is not None:
        now = now.replace(tzinfo=timezone.utc)
    days_to_expiry = (expiry_date - now).days
    
    if days_to_expiry < 0:
        return "EXPIRED"
    elif days_to_expiry <= 7:
        return "CRITICAL"
    elif days_to_expiry <= 30:
        return "EXPIRING_SOON"
    else:
        return "ACTIVE"

def update_all_batch_statuses(db: Session):
    batches = db.query(ProductBatch).all()
    for batch in batches:
        new_status = calculate_status(batch.expiry_date)
        if batch.status != new_status:
            batch.status = new_status
            batch.updated_at = datetime.utcnow()
    db.commit()

def register_batch(db: Session, req: BatchRegistrationRequest, performed_by: str) -> ProductBatch:
    # Validate dependencies
    product = db.query(Product).filter(Product.id == req.product_id).first()
    if not product:
        raise HTTPException(status_code=400, detail="Product not found")
        
    supplier = db.query(Supplier).filter(Supplier.id == req.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=400, detail="Supplier not found")
        
    # Validate uniqueness
    existing_batch = db.query(ProductBatch).filter(ProductBatch.batch_number == req.batch_number).first()
    if existing_batch:
        raise HTTPException(status_code=400, detail="Batch number already exists")
        
    status = calculate_status(req.expiry_date)
    
    # Create batch
    new_batch = ProductBatch(
        product_id=req.product_id,
        supplier_id=req.supplier_id,
        barcode=req.barcode,
        batch_number=req.batch_number,
        quantity=req.quantity,
        remaining_quantity=req.quantity,
        manufacturing_date=req.manufacturing_date,
        expiry_date=req.expiry_date,
        status=status,
        created_at=datetime.utcnow()
    )
    
    db.add(new_batch)
    db.commit()
    db.refresh(new_batch)
    
    # Sync Inventory
    inventory = db.query(Inventory).filter(Inventory.product_id == req.product_id).first()
    if inventory:
        inventory.quantity_on_hand += req.quantity
        inventory.last_updated = datetime.utcnow()
    else:
        inventory = Inventory(
            product_id=req.product_id,
            quantity_on_hand=req.quantity,
            last_updated=datetime.utcnow()
        )
        db.add(inventory)
        
    # Create logs
    log_batch = InventoryRegistrationLog(
        product_id=req.product_id,
        batch_id=new_batch.id,
        action="CREATE_BATCH",
        quantity=req.quantity,
        performed_by=performed_by,
        timestamp=datetime.utcnow()
    )
    db.add(log_batch)
    
    log_inv = InventoryRegistrationLog(
        product_id=req.product_id,
        batch_id=new_batch.id,
        action="INVENTORY_INCREASE",
        quantity=req.quantity,
        performed_by="SYSTEM",
        timestamp=datetime.utcnow()
    )
    db.add(log_inv)
    
    db.commit()
    return new_batch

def get_stats(db: Session):
    update_all_batch_statuses(db)
    
    total = db.query(ProductBatch).count()
    active = db.query(ProductBatch).filter(ProductBatch.status == "ACTIVE").count()
    expiring = db.query(ProductBatch).filter(ProductBatch.status == "EXPIRING_SOON").count()
    critical = db.query(ProductBatch).filter(ProductBatch.status == "CRITICAL").count()
    
    return {
        "total_batches": total,
        "active_batches": active,
        "expiring_soon": expiring,
        "critical_batches": critical
    }
