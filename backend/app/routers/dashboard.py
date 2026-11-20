from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
from decimal import Decimal

from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.routers.auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Total Sales Revenue
    total_sales = db.query(func.sum(models.Sale.total_price)).scalar() or Decimal('0.00')
    
    # 2. Total Expenses
    total_expenses = db.query(func.sum(models.Expense.amount)).scalar() or Decimal('0.00')
    
    # 3. Inventory Value
    # Query all products and their inventories to compute total value
    inventory_items = db.query(models.Product.price, models.Inventory.quantity_on_hand).join(
        models.Inventory, models.Product.id == models.Inventory.product_id
    ).all()
    
    total_inventory_value = sum(item[0] * item[1] for item in inventory_items) if inventory_items else Decimal('0.00')
    
    # 4. SKU Counts
    total_skus = db.query(models.Product).count()
    
    # 5. Low stock counts
    low_stock_count = db.query(models.Inventory).filter(
        models.Inventory.quantity_on_hand <= models.Inventory.reorder_point
    ).count()

    # 6. Active AI Recommendations Count
    ai_recs_count = db.query(models.Recommendation).filter(
        models.Recommendation.action_status == "pending"
    ).count()
    
    return {
        "total_sales": float(total_sales),
        "total_expenses": float(total_expenses),
        "net_profit": float(total_sales - total_expenses),
        "inventory_value": float(total_inventory_value),
        "total_skus": total_skus,
        "low_stock_count": low_stock_count,
        "ai_recommendations_count": ai_recs_count
    }

@router.get("/widgets")
def get_dashboard_widgets(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Low Stock Products (limit 5)
    low_stock_records = db.query(models.Inventory).filter(
        models.Inventory.quantity_on_hand <= models.Inventory.reorder_point
    ).limit(5).all()
    
    low_stock_list = []
    for item in low_stock_records:
        low_stock_list.append({
            "product_id": item.product_id,
            "name": item.product.name,
            "sku": item.product.sku,
            "quantity_on_hand": item.quantity_on_hand,
            "reorder_point": item.reorder_point
        })
        
    # 2. Fast Moving Products
    # Sum sale quantity grouped by product_id
    sales_by_product = db.query(
        models.Sale.product_id,
        func.sum(models.Sale.quantity).label("total_qty")
    ).group_by(models.Sale.product_id).order_by(func.sum(models.Sale.quantity).desc()).limit(5).all()
    
    fast_moving = []
    for item in sales_by_product:
        prod = db.query(models.Product).filter(models.Product.id == item[0]).first()
        if prod:
            fast_moving.append({
                "product_id": prod.id,
                "name": prod.name,
                "sku": prod.sku,
                "total_sold": int(item[1])
            })
            
    # 3. Slow Moving Products
    # High stock, but low or zero sales.
    # We find products where quantity_on_hand > 20, and get their total sales.
    high_stock_prods = db.query(models.Inventory).filter(models.Inventory.quantity_on_hand >= 15).all()
    slow_moving = []
    for item in high_stock_prods:
        # Sum sales in last 30 days
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        sales_sum = db.query(func.sum(models.Sale.quantity)).filter(
            models.Sale.product_id == item.product_id,
            models.Sale.sale_date >= thirty_days_ago
        ).scalar() or 0
        
        slow_moving.append({
            "product_id": item.product_id,
            "name": item.product.name,
            "sku": item.product.sku,
            "quantity_on_hand": item.quantity_on_hand,
            "sales_last_30_days": int(sales_sum)
        })
    # Sort by sales asc, quantity desc
    slow_moving = sorted(slow_moving, key=lambda x: (x["sales_last_30_days"], -x["quantity_on_hand"]))[:5]

    # 4. Future AI Recommendations (limit 5)
    recommendations = db.query(models.Recommendation).filter(
        models.Recommendation.action_status == "pending"
    ).order_by(models.Recommendation.impact_score.desc()).limit(5).all()
    
    ai_recs = []
    for rec in recommendations:
        ai_recs.append({
            "id": rec.id,
            "product_name": rec.product.name if rec.product else "System Wide",
            "type": rec.type,
            "title": rec.title,
            "description": rec.description,
            "impact_score": rec.impact_score,
            "agent_id": rec.agent_id
        })
        
    return {
        "low_stock": low_stock_list,
        "fast_moving": fast_moving,
        "slow_moving": slow_moving,
        "ai_recommendations": ai_recs
    }

@router.get("/charts")
def get_dashboard_charts(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Sales & Expenses Monthly Trend (Last 6 Months)
    # Group in Python to be database agnostic (MySQL/SQLite compliant)
    today = datetime.now(timezone.utc)
    six_months_ago = datetime(today.year, today.month, 1) - timedelta(days=150) # Approx 5-6 months ago
    
    sales = db.query(models.Sale.total_price, models.Sale.sale_date).filter(
        models.Sale.sale_date >= six_months_ago
    ).all()
    
    expenses = db.query(models.Expense.amount, models.Expense.expense_date).filter(
        models.Expense.expense_date >= six_months_ago
    ).all()
    
    # Generate labels for last 6 months
    monthly_data = {}
    for i in range(6):
        month_dt = today - timedelta(days=30 * i)
        month_key = month_dt.strftime("%Y-%m")
        month_name = month_dt.strftime("%b %Y")
        monthly_data[month_key] = {
            "name": month_name,
            "sales": 0.0,
            "expenses": 0.0
        }
        
    # Aggregate sales
    for amount, date in sales:
        mkey = date.strftime("%Y-%m")
        if mkey in monthly_data:
            monthly_data[mkey]["sales"] += float(amount)
            
    # Aggregate expenses
    for amount, date in expenses:
        mkey = date.strftime("%Y-%m")
        if mkey in monthly_data:
            monthly_data[mkey]["expenses"] += float(amount)
            
    # Sort chronologically
    trend_chart = [monthly_data[k] for k in sorted(monthly_data.keys())]
    
    # 2. Category Distribution (Inventory Value by Category)
    category_query = db.query(
        models.Product.category,
        func.sum(models.Product.price * models.Inventory.quantity_on_hand)
    ).join(
        models.Inventory, models.Product.id == models.Inventory.product_id
    ).group_by(models.Product.category).all()
    
    category_distribution = []
    for cat, val in category_query:
        category_distribution.append({
            "category": cat or "Uncategorized",
            "value": float(val or 0.0)
        })
        
    # 3. Expense breakdown by category
    expense_categories = db.query(
        models.Expense.category,
        func.sum(models.Expense.amount)
    ).group_by(models.Expense.category).all()
    
    expense_breakdown = []
    for cat, val in expense_categories:
        expense_breakdown.append({
            "category": cat.capitalize(),
            "value": float(val or 0.0)
        })
        
    return {
        "monthly_trend": trend_chart,
        "category_distribution": category_distribution,
        "expense_breakdown": expense_breakdown
    }

# ==================== AI-CENTER ROUTERS ====================

@router.get("/forecasts", response_model=List[schemas.ForecastResponse])
def get_all_forecasts(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Forecast).all()

@router.get("/recommendations", response_model=List[schemas.RecommendationResponse])
def get_all_recommendations(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Recommendation).all()

@router.put("/recommendations/{rec_id}", response_model=schemas.RecommendationResponse)
def update_recommendation(
    rec_id: int,
    rec_in: schemas.RecommendationUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    rec = db.query(models.Recommendation).filter(models.Recommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    rec.action_status = rec_in.action_status
    db.commit()
    db.refresh(rec)
    return rec

@router.get("/decisions", response_model=List[schemas.AgentDecisionResponse])
def get_all_decisions(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.AgentDecision).all()

@router.put("/decisions/{decision_id}", response_model=schemas.AgentDecisionResponse)
def update_decision(
    decision_id: int,
    decision_in: schemas.AgentDecisionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    decision = db.query(models.AgentDecision).filter(models.AgentDecision.id == decision_id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Agent Decision not found")
    decision.status = decision_in.status
    decision.approved_by_id = decision_in.approved_by_id or current_user.id
    db.commit()
    db.refresh(decision)
    return decision

# ==================== EXECUTIVE DECISIONS STATUS UPDATE ====================

class ExecutiveDecisionStatusUpdate(schemas.BaseModel):
    status: str  # Pending, Approved, Rejected, Executed

@router.put("/executive-decisions/{decision_id}")
def update_executive_decision_status(
    decision_id: int,
    status_update: ExecutiveDecisionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update the status of an ExecutiveDecision (for procurement approval workflow)"""
    from app.models.models import ExecutiveDecision
    decision = db.query(ExecutiveDecision).filter(ExecutiveDecision.id == decision_id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Executive Decision not found")
    decision.status = status_update.status
    db.commit()
    db.refresh(decision)
    return {
        "id": decision.id,
        "product_id": decision.product_id,
        "decision_type": decision.decision_type,
        "status": decision.status,
        "priority": decision.priority
    }
