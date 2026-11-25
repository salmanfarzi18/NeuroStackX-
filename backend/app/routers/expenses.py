from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/expenses", tags=["expenses"])

write_access = check_role(["admin", "manager"])

@router.get("", response_model=List[schemas.ExpenseResponse], include_in_schema=False)
@router.get("/", response_model=List[schemas.ExpenseResponse])
def read_expenses(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Expense).order_by(models.Expense.expense_date.desc()).all()

@router.post("", response_model=schemas.ExpenseResponse, include_in_schema=False)
@router.post("/", response_model=schemas.ExpenseResponse)
def create_expense(
    expense_in: schemas.ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    expense = models.Expense(
        category=expense_in.category,
        amount=expense_in.amount,
        expense_date=expense_in.expense_date or datetime.now(timezone.utc),
        description=expense_in.description
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    expense = db.query(models.Expense).filter(models.Expense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense record not found")
    db.delete(expense)
    db.commit()
    return
