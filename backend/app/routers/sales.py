from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/sales", tags=["sales"])

# Sales posting access (admin, manager, staff)
write_access = check_role(["admin", "manager", "staff"])

@router.get("", response_model=List[schemas.SaleResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.SaleResponse])
def read_sales(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Sale).order_by(models.Sale.sale_date.desc()).all()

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
        
    inventory = db.query(models.Inventory).filter(models.Inventory.product_id == sale_in.product_id).first()
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory record not found")
        
    if inventory.quantity_on_hand < sale_in.quantity:
        raise HTTPException(
            status_code=400, 
            detail=f"Insufficient stock. Available: {inventory.quantity_on_hand}, Requested: {sale_in.quantity}"
        )
        
    # Deduct stock
    inventory.quantity_on_hand -= sale_in.quantity
    inventory.last_updated = datetime.now(timezone.utc)
    
    # Calculate prices
    total = product.price * sale_in.quantity
    
    sale = models.Sale(
        product_id=sale_in.product_id,
        quantity=sale_in.quantity,
        unit_price=product.price,
        total_price=total,
        sale_date=datetime.now(timezone.utc)
    )
    db.add(sale)
    
    # ==================== PHASE 8: FEFO ENGINE ====================
    # Consume from ProductBatches
    try:
        from app.models.models import ProductBatch, InventoryRegistrationLog
        batches = db.query(ProductBatch).filter(
            ProductBatch.product_id == sale_in.product_id,
            ProductBatch.remaining_quantity > 0
        ).order_by(ProductBatch.expiry_date.asc()).all()
        
        remaining_to_deduct = sale_in.quantity
        for batch in batches:
            if remaining_to_deduct <= 0:
                break
                
            deduct_qty = min(batch.remaining_quantity, remaining_to_deduct)
            batch.remaining_quantity -= deduct_qty
            batch.updated_at = datetime.now(timezone.utc)
            remaining_to_deduct -= deduct_qty
            
            # FEFO Log
            fefo_log = InventoryRegistrationLog(
                product_id=sale_in.product_id,
                batch_id=batch.id,
                action="FEFO_CONSUMPTION",
                quantity=deduct_qty,
                performed_by=current_user.username if hasattr(current_user, 'username') else "SYSTEM",
                timestamp=datetime.now(timezone.utc)
            )
            db.add(fefo_log)
    except Exception as e:
        # Gracefully handle if Phase 8 models aren't fully migrated yet in some test scenarios
        print("FEFO ENGINE EXCEPTION:", e)
        import traceback
        traceback.print_exc()
        pass
    
    db.commit()
    db.refresh(sale)
    return sale
