from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/products", tags=["products"])

write_access = check_role(["admin", "manager"])

@router.get("", response_model=List[schemas.ProductResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.ProductResponse])
def read_products(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Product).offset(skip).limit(limit).all()

@router.get("/{product_id}", response_model=schemas.ProductResponse)
def read_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.post("", response_model=schemas.ProductResponse, include_in_schema=False)
@router.post("/", response_model=schemas.ProductResponse)
def create_product(
    product_in: schemas.ProductCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    # Check SKU
    db_prod = db.query(models.Product).filter(models.Product.sku == product_in.sku).first()
    if db_prod:
        raise HTTPException(status_code=400, detail="Product SKU already exists")
        
    product = models.Product(
        name=product_in.name,
        sku=product_in.sku,
        description=product_in.description,
        category=product_in.category,
        price=product_in.price,
        supplier_id=product_in.supplier_id
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    
    # Initialize Inventory entry automatically
    inventory = models.Inventory(
        product_id=product.id,
        quantity_on_hand=product_in.initial_stock or 0,
        reorder_point=product_in.reorder_point if product_in.reorder_point is not None else 10
    )
    db.add(inventory)
    db.commit()
    
    return product

@router.put("/{product_id}", response_model=schemas.ProductResponse)
def update_product(
    product_id: int,
    product_in: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    if product_in.sku is not None and product_in.sku != product.sku:
        db_prod = db.query(models.Product).filter(models.Product.sku == product_in.sku).first()
        if db_prod:
            raise HTTPException(status_code=400, detail="Product SKU already exists")
            
    for key, value in product_in.model_dump(exclude_unset=True).items():
        setattr(product, key, value)
        
    db.commit()
    db.refresh(product)
    return product

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    try:
        db.delete(product)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cannot delete product: it has associated sales, inventory, or forecast records. "
                   "Archive the product or remove dependent records first."
        )
    return
