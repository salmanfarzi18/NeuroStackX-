from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/suppliers", tags=["suppliers"])

# Read access for everyone, write access for admin/manager
write_access = check_role(["admin", "manager"])

@router.get("", response_model=List[schemas.SupplierResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.SupplierResponse])
def read_suppliers(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Supplier).offset(skip).limit(limit).all()

@router.post("", response_model=schemas.SupplierResponse, include_in_schema=False)
@router.post("/", response_model=schemas.SupplierResponse)
def create_supplier(
    supplier_in: schemas.SupplierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    supplier = models.Supplier(**supplier_in.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier

@router.put("/{supplier_id}", response_model=schemas.SupplierResponse)
def update_supplier(
    supplier_id: int,
    supplier_in: schemas.SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
        
    for key, value in supplier_in.model_dump(exclude_unset=True).items():
        setattr(supplier, key, value)
        
    db.commit()
    db.refresh(supplier)
    return supplier

@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
        
    # Check if supplier has products linked
    if len(supplier.products) > 0:
        raise HTTPException(
            status_code=400, 
            detail="Cannot delete supplier with active product associations. Remove products first."
        )
        
    db.delete(supplier)
    db.commit()
    return
