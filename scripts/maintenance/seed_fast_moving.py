import sys
import os
import random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import SessionLocal
from app.models.models import Product, Sale, FastMovingAssessment, StockoutPrediction
from app.agents.fast_moving_agent.service import FastMovingAgentService

def seed_fast_moving_data():
    db = SessionLocal()
    
    # 1. Clear old sales from the last 14 days to start fresh
    now = datetime.utcnow()
    two_weeks_ago = now - timedelta(days=14)
    db.query(Sale).filter(Sale.sale_date >= two_weeks_ago).delete()
    db.commit()

    products = db.query(Product).all()
    if not products:
        print("No products found!")
        return

    print(f"Found {len(products)} products. Seeding sales data...")

    # We will pick a few products and give them massive sales in the last 7 days compared to the 7 days before that.
    
    # Pick top 5 products to be fast moving
    fast_products = products[:5]
    
    for i, p in enumerate(fast_products):
        # Previous period sales (7-14 days ago)
        prev_sales_qty = random.randint(10, 50)
        
        # Current period sales (0-7 days ago) - make it explosive or high growth
        if i == 0:
            curr_sales_qty = prev_sales_qty * 3 # Explosive Demand
        elif i == 1:
            curr_sales_qty = int(prev_sales_qty * 1.9) # High Growth
        else:
            curr_sales_qty = int(prev_sales_qty * 1.4) # Fast moving

        # Insert previous period sales
        db.add(Sale(
            product_id=p.id,
            quantity=prev_sales_qty,
            unit_price=p.price,
            total_price=prev_sales_qty * p.price,
            sale_date=now - timedelta(days=10)
        ))

        # Insert current period sales
        db.add(Sale(
            product_id=p.id,
            quantity=curr_sales_qty,
            unit_price=p.price,
            total_price=curr_sales_qty * p.price,
            sale_date=now - timedelta(days=2)
        ))
        
        # Give them low stock to trigger stockout
        if p.inventory:
            p.inventory.quantity_on_hand = random.randint(5, 20)

    db.commit()
    print("Sales data seeded.")

    # 2. Run Analysis
    print("Running Fast Moving Agent Analysis...")
    service = FastMovingAgentService(db)
    service.run_analysis()
    
    print("Analysis complete. Check the UI!")

if __name__ == "__main__":
    seed_fast_moving_data()
