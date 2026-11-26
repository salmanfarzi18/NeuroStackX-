from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func, update
from typing import List
from datetime import datetime, timedelta, timezone

from app.agents.digital_twin_agent.rack_engine import RackEngine
from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/sales", tags=["sales"])

write_access = check_role(["admin", "manager"])

@router.get("", response_model=List[schemas.SaleResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.SaleResponse])
def read_sales(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Sale).options(selectinload(models.Sale.product)).order_by(
        models.Sale.sale_date.desc(), models.Sale.id.desc(),
    ).all()

@router.post("", response_model=schemas.SaleResponse, include_in_schema=False)
@router.post("/", response_model=schemas.SaleResponse)
def create_sale(
    sale_in: schemas.SaleCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    product = db.query(models.Product).filter(models.Product.id == sale_in.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    records = db.query(models.Inventory).filter(models.Inventory.product_id == sale_in.product_id).limit(2).all()
    if not records:
        raise HTTPException(status_code=404, detail="Inventory record not found")
    if len(records) > 1:
        raise HTTPException(status_code=409, detail="This product is stocked at multiple warehouses. Select its warehouse-specific workflow.")

    now = datetime.now(timezone.utc)
    india_day = now.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
    lot_cutoff = datetime.combine(india_day, datetime.min.time())
    inventory = records[0]
    quantity = sale_in.quantity
    updated = db.execute(update(models.Inventory).where(
        models.Inventory.id == inventory.id,
        models.Inventory.quantity_on_hand - func.coalesce(models.Inventory.reserved_quantity, 0) >= quantity,
    ).values(
        quantity_on_hand=models.Inventory.quantity_on_hand - quantity,
        last_updated=now,
    ).execution_options(synchronize_session=False))
    if updated.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=400, detail="Insufficient unreserved stock for this sale.")

    batches = db.query(models.ProductBatch).filter_by(product_id=product.id).order_by(
        models.ProductBatch.expiry_date, models.ProductBatch.id,
    ).with_for_update().all()
    eligible = [
        batch for batch in batches
        if batch.expiry_date >= lot_cutoff and batch.remaining_quantity > 0
        and (batch.status or "").upper() not in {"EXPIRED", "QUARANTINED", "HOLD"}
    ]
    if batches and sum(batch.remaining_quantity for batch in eligible) < quantity:
        db.rollback()
        raise HTTPException(status_code=409, detail="There are too few units in sellable batches. Verify expiry and holds.")

    remaining = quantity
    affected_racks = set()
    for batch in eligible:
        consumed = min(batch.remaining_quantity, remaining)
        batch.remaining_quantity -= consumed
        batch.updated_at = now
        placed_stock = db.query(models.RackProduct).filter_by(batch_id=batch.id, product_id=product.id).filter(
            models.RackProduct.quantity > 0,
        ).order_by(models.RackProduct.id).with_for_update().all()
        still_to_pick = consumed
        for placement in placed_stock:
            picked = min(placement.quantity, still_to_pick)
            placement.quantity -= picked
            placement.updated_at = now
            affected_racks.add(placement.rack_id)
            still_to_pick -= picked
            if still_to_pick == 0:
                break
        db.add(models.InventoryRegistrationLog(
            product_id=product.id, batch_id=batch.id, action="FEFO_CONSUMPTION", quantity=consumed,
            performed_by=current_user.username, timestamp=now,
        ))
        remaining -= consumed
        if remaining == 0:
            break

    rack_engine = RackEngine(db)
    racks = db.query(models.WarehouseRack).filter(models.WarehouseRack.id.in_(affected_racks)).order_by(
        models.WarehouseRack.id,
    ).with_for_update().all()
    for rack in racks:
        health = rack_engine.analyze_rack(rack)
        rack.current_utilization = health["stored"]
        rack.utilization_percentage = health["utilization_percentage"]
        rack.health_score = health["health_score"]
        rack.status = health["status"]
        rack.updated_at = now

    sale = models.Sale(
        product_id=sale_in.product_id,
        quantity=quantity,
        unit_price=product.price,
        total_price=product.price * quantity,
        sale_date=now,
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    return sale
