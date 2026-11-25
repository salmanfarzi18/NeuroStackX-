from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/inventory", tags=["inventory"])

# Write/adjust access for admin, manager, staff (staff can adjust stock levels on receiving or shipping)
write_access = check_role(["admin", "manager", "staff"])

@router.get("", response_model=List[schemas.InventoryResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.InventoryResponse])
def read_inventory(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Inventory).all()

@router.get("/low-stock", response_model=List[schemas.InventoryResponse])
def get_low_stock(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Inventory).filter(
        models.Inventory.quantity_on_hand <= models.Inventory.reorder_point
    ).all()

@router.put("/{product_id}", response_model=schemas.InventoryResponse)
def update_inventory_points(
    product_id: int,
    inventory_in: schemas.InventoryUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(check_role(["admin", "manager"]))
):
    inventory = db.query(models.Inventory).filter(models.Inventory.product_id == product_id).first()
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory record not found")
        
    if inventory_in.quantity_on_hand is not None:
        inventory.quantity_on_hand = inventory_in.quantity_on_hand
    if inventory_in.reorder_point is not None:
        inventory.reorder_point = inventory_in.reorder_point
        
    db.commit()
    db.refresh(inventory)
    return inventory

@router.post("/{product_id}/adjust", response_model=schemas.InventoryResponse)
def adjust_stock(
    product_id: int,
    adjustment: schemas.InventoryAdjustment,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    records = db.query(models.Inventory).filter(models.Inventory.product_id == product_id).limit(2).all()
    if not records:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    if len(records) > 1:
        raise HTTPException(status_code=409, detail="This product has stock in multiple warehouses. Use a warehouse-specific workflow.")
    inventory = records[0]
    delta = adjustment.quantity_change
    if delta == 0:
        raise HTTPException(status_code=422, detail="Enter a non-zero quantity adjustment.")
    result = db.execute(update(models.Inventory).where(
        models.Inventory.id == inventory.id,
        models.Inventory.quantity_on_hand + delta >= 0,
        models.Inventory.quantity_on_hand + delta <= 2_000_000_000,
    ).values(
        quantity_on_hand=models.Inventory.quantity_on_hand + delta,
        last_updated=datetime.now(timezone.utc),
    ).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="This adjustment would move stock outside its allowed range.")
    db.add(models.InventoryRegistrationLog(
        product_id=product_id, action="INVENTORY_INCREASE" if delta > 0 else "INVENTORY_DECREASE",
        quantity=abs(delta), performed_by=current_user.username,
    ))
    db.commit()
    db.refresh(inventory)
    return inventory
