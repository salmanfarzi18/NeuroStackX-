from fastapi import APIRouter, Depends, HTTPException, status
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
    inventory = db.query(models.Inventory).filter(models.Inventory.product_id == product_id).first()
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory record not found")
        
    new_qty = inventory.quantity_on_hand + adjustment.quantity_change
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Insufficient stock. Cannot adjust below zero.")
        
    inventory.quantity_on_hand = new_qty
    inventory.last_updated = datetime.now(timezone.utc)
    db.commit()
    db.refresh(inventory)
    return inventory
