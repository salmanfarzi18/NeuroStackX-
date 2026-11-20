from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.models import User, ProductBatch, InventoryRegistrationLog
from app.routers.auth import get_current_user, check_role
from app.barcode.schemas import BatchRegistrationRequest, BatchResponse, BarcodeLookupRequest, BarcodeLookupResponse, RegistrationStats
from app.barcode.barcode_lookup import lookup_barcode
from app.barcode import batch_service

router = APIRouter(prefix="/batch", tags=["registration"])

# Access control
admin_manager_access = check_role(["admin", "manager"])
read_access = check_role(["admin", "manager", "staff"])

@router.post("/register", response_model=BatchResponse)
def register_new_batch(
    req: BatchRegistrationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_manager_access)
):
    try:
        return batch_service.register_batch(db, req, performed_by=current_user.username)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/lookup", response_model=BarcodeLookupResponse)
def lookup_product_by_barcode(
    req: BarcodeLookupRequest,
    current_user: User = Depends(read_access)
):
    product_info = lookup_barcode(req.barcode)
    if not product_info:
        raise HTTPException(status_code=404, detail="Barcode not found in catalog")
    return product_info

@router.get("/all", response_model=List[BatchResponse])
def get_all_batches(
    db: Session = Depends(get_db),
    current_user: User = Depends(read_access)
):
    batch_service.update_all_batch_statuses(db)
    return db.query(ProductBatch).order_by(ProductBatch.expiry_date.asc()).all()

@router.get("/product/{product_id}", response_model=List[BatchResponse])
def get_batches_by_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(read_access)
):
    batch_service.update_all_batch_statuses(db)
    return db.query(ProductBatch).filter(ProductBatch.product_id == product_id).order_by(ProductBatch.expiry_date.asc()).all()

@router.get("/{batch_id}", response_model=BatchResponse)
def get_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(read_access)
):
    batch = db.query(ProductBatch).filter(ProductBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    batch.status = batch_service.calculate_status(batch.expiry_date)
    return batch

@router.put("/{batch_id}", response_model=BatchResponse)
def update_batch(
    batch_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_manager_access)
):
    batch = db.query(ProductBatch).filter(ProductBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
        
    old_qty = batch.quantity
    batch.quantity = quantity
    batch.remaining_quantity += (quantity - old_qty) # adjust remaining appropriately
    if batch.remaining_quantity < 0:
        batch.remaining_quantity = 0
    batch.updated_at = datetime.now(timezone.utc)
    
    # Log update
    log = InventoryRegistrationLog(
        product_id=batch.product_id,
        batch_id=batch.id,
        action="UPDATE_BATCH",
        quantity=quantity,
        performed_by=current_user.username,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(log)
    db.commit()
    db.refresh(batch)
    return batch

@router.delete("/{batch_id}")
def delete_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_role(["admin"]))
):
    # Soft delete -> we could set status = DELETED, but for now we'll just delete it 
    # or set remaining_qty = 0 to avoid breaking history. The requirement asks for soft delete.
    batch = db.query(ProductBatch).filter(ProductBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    batch.status = "DELETED"
    batch.remaining_quantity = 0
    batch.updated_at = datetime.now(timezone.utc)
    
    log = InventoryRegistrationLog(
        product_id=batch.product_id,
        batch_id=batch.id,
        action="DELETE_BATCH",
        quantity=0,
        performed_by=current_user.username,
        timestamp=datetime.now(timezone.utc)
    )
    db.add(log)
    db.commit()
    return {"message": "Batch soft deleted"}

@router.get("/stats/summary", response_model=RegistrationStats)
def get_registration_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(read_access)
):
    return batch_service.get_stats(db)
