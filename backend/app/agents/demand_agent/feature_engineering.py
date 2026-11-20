import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import models

def get_product_sales_series(db: Session, product_id: int, end_date: datetime, lookback_days: int = 180) -> pd.Series:
    """
    Fetches sales history for a product up to end_date, fills missing days with 0,
    and returns a pandas Series indexed by date.
    """
    start_date = end_date - timedelta(days=lookback_days)
    
    # Query sales for product in range
    sales = db.query(models.Sale.quantity, models.Sale.sale_date).filter(
        models.Sale.product_id == product_id,
        models.Sale.sale_date >= start_date,
        models.Sale.sale_date <= end_date
    ).all()
    
    # Generate full date range
    date_range = pd.date_range(start=start_date.date(), end=end_date.date())
    df = pd.DataFrame(index=date_range)
    df['quantity'] = 0.0
    
    # Populate sales quantity
    for qty, sale_date in sales:
        dt = sale_date.date()
        if dt in df.index:
            df.loc[dt, 'quantity'] += float(qty)
            
    return df['quantity']

def build_features_for_product(db: Session, product_id: int, target_date: datetime) -> dict:
    """
    Constructs the feature dictionary for a specific product up to a target_date.
    This is used for both training history and current inference.
    """
    # Fetch historical sales series
    series = get_product_sales_series(db, product_id, target_date)
    
    # Query product catalog details
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    inventory = db.query(models.Inventory).filter(models.Inventory.product_id == product_id).first()
    
    current_stock = float(inventory.quantity_on_hand) if inventory else 0.0
    reorder_point = float(inventory.reorder_point) if inventory else 10.0
    price = float(product.price) if product else 0.0
    
    # Basic Aggregations
    sales_last_7d = float(series.iloc[-7:].sum())
    sales_last_14d = float(series.iloc[-14:].sum())
    sales_last_30d = float(series.iloc[-30:].sum())
    
    sales_prior_14d = float(series.iloc[-28:-14].sum())
    
    # 1. Rolling averages
    rolling_mean_7d = float(series.iloc[-7:].mean())
    rolling_mean_30d = float(series.iloc[-30:].mean())
    
    # 2. Growth Rate (percentage increase/decrease in last 14 days vs prior 14 days)
    growth_rate = 0.0
    if sales_prior_14d > 0:
        growth_rate = (sales_last_14d - sales_prior_14d) / sales_prior_14d
    
    # 3. Product Velocity Class
    # Classify based on daily average units sold in last 30 days
    daily_sales_rate = sales_last_30d / 30.0
    if daily_sales_rate > 2.0:
        velocity_class = 2.0 # Fast Moving
    elif daily_sales_rate > 0.5:
        velocity_class = 1.0 # Medium Moving
    else:
        velocity_class = 0.0 # Slow Moving
        
    # 4. Seasonal Trend (simple day-of-week and month indicators)
    day_of_week = float(target_date.weekday())
    day_of_month = float(target_date.day)
    month = float(target_date.month)
    
    # 5. Sales Frequency (fraction of active sales days in last 30 days)
    active_days = float((series.iloc[-30:] > 0).sum())
    sales_frequency = active_days / 30.0
    
    return {
        "product_id": product_id,
        "price": price,
        "current_stock": current_stock,
        "reorder_point": reorder_point,
        "sales_last_7d": sales_last_7d,
        "sales_last_14d": sales_last_14d,
        "sales_last_30d": sales_last_30d,
        "rolling_mean_7d": rolling_mean_7d,
        "rolling_mean_30d": rolling_mean_30d,
        "growth_rate": growth_rate,
        "velocity_class": velocity_class,
        "sales_frequency": sales_frequency,
        "day_of_week": day_of_week,
        "day_of_month": day_of_month,
        "month": month
    }
