from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_password_hash
from app.models import models
from app.schemas import schemas
from app.routers.auth import check_role

router = APIRouter(prefix="/users", tags=["users"])

# Admin check dependency
admin_only = check_role(["admin"])

@router.get("", response_model=List[schemas.UserResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.UserResponse])
def read_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(admin_only)
):
    return db.query(models.User).offset(skip).limit(limit).all()

@router.post("", response_model=schemas.UserResponse, include_in_schema=False)
@router.post("/", response_model=schemas.UserResponse)
def create_user(
    user_in: schemas.UserCreate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(admin_only)
):
    # Check if exists
    db_user = db.query(models.User).filter(models.User.username == user_in.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    db_email = db.query(models.User).filter(models.User.email == user_in.email).first()
    if db_email:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    if len(user_in.password.encode("utf-8")) > 72:
        raise HTTPException(status_code=422, detail="Use a password with at most 72 UTF-8 bytes.")
    hashed_pw = get_password_hash(user_in.password)
    user = models.User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hashed_pw,
        role=user_in.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.put("/{user_id}", response_model=schemas.UserResponse)
def update_user(
    user_id: int, 
    user_in: schemas.UserUpdate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(admin_only)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user_in.username is not None:
        user.username = user_in.username
    if user_in.email is not None:
        user.email = user_in.email
    if user_in.password is not None:
        if len(user_in.password.encode("utf-8")) > 72:
            raise HTTPException(status_code=422, detail="Use a password with at most 72 UTF-8 bytes.")
        user.hashed_password = get_password_hash(user_in.password)
        db.query(models.BrowserSession).filter(models.BrowserSession.user_id == user.id).delete()
        db.query(models.PasswordReset).filter(models.PasswordReset.user_id == user.id).delete()
    if user_in.role is not None:
        user.role = user_in.role
        
    db.commit()
    db.refresh(user)
    return user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(admin_only)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete currently logged in admin user")
        
    db.delete(user)
    db.commit()
    return
