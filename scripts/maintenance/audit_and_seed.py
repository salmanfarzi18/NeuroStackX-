import sys
import os
import random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import SessionLocal
from app.models.models import (
    Product, Inventory, Sale, Forecast, 
    FastMovingAssessment, StockoutPrediction, FastMovingStatistic
)
from app.agents.fast_moving_agent.service import FastMovingAgentService

def main():
    db = SessionLocal()
    
    # STEP 1 - Data Audit
    print("--- STEP 1: DATA AUDIT BEFORE SEED ---")
    print(f"Products: {db.query(Product).count()}")
    print(f"Inventory: {db.query(Inventory).count()}")
    print(f"Sales: {db.query(Sale).count()}")
    print(f"Forecasts: {db.query(Forecast).count()}")
    print(f"Assessments: {db.query(FastMovingAssessment).count()}")
    print(f"Stockout Predictions: {db.query(StockoutPrediction).count()}")
    print(f"Statistics: {db.query(FastMovingStatistic).count()}")
    
    # Write initial audit
    with open('../fast_moving_data_audit.md', 'w') as f:
        f.write("# Fast Moving Intelligence Data Audit\n\n")
        f.write(f"- Products: {db.query(Product).count()}\n")
        f.write(f"- Inventory: {db.query(Inventory).count()}\n")
        f.write(f"- Sales: {db.query(Sale).count()}\n")
        f.write(f"- Forecasts: {db.query(Forecast).count()}\n")

    # STEP 4 - Generate Demo Data
    print("\n--- STEP 4: GENERATING DEMO DATA ---")
    
    # We want to ensure Oreo, Rice, Chocolate, Milk, Coffee, Soft Drinks exist.
    targets = {
        "Oreo": 1.15, # 15% -> WATCHLIST
        "Rice": 1.45, # 45% -> FAST MOVING
        "Chocolate": 1.85, # 85% -> HIGH GROWTH
        "Soft Drinks": 2.50, # 150% -> EXPLOSIVE DEMAND
        "Milk": 1.05, # Normal
        "Coffee": 1.05 # Normal
    }
    
    now = datetime.utcnow()
    
    # Delete recent sales to clear slate
    two_weeks_ago = now - timedelta(days=14)
    db.query(Sale).filter(Sale.sale_date >= two_weeks_ago).delete()
    db.commit()

    for p_name, target_multiplier in targets.items():
        # Check if product exists
        prod = db.query(Product).filter(Product.name == p_name).first()
        if not prod:
            prod = Product(
                name=p_name,
                sku=f"DEMO-{p_name.upper().replace(' ', '')}",
                category="Demo",
                price=10.0,
                supplier_id=1
            )
            db.add(prod)
            db.commit()
            db.refresh(prod)
            
        # Ensure inventory
        inv = db.query(Inventory).filter(Inventory.product_id == prod.id).first()
        if not inv:
            inv = Inventory(product_id=prod.id, quantity_on_hand=50, reorder_point=10)
            db.add(inv)
            db.commit()
        else:
            inv.quantity_on_hand = random.randint(10, 40)
            db.commit()

        # Add Sales
        prev_sales = 100
        curr_sales = int(prev_sales * target_multiplier)
        
        # Add Prev
        db.add(Sale(
            product_id=prod.id,
            quantity=prev_sales,
            unit_price=prod.price,
            total_price=prev_sales * prod.price,
            sale_date=now - timedelta(days=10)
        ))
        
        # Add Curr
        db.add(Sale(
            product_id=prod.id,
            quantity=curr_sales,
            unit_price=prod.price,
            total_price=curr_sales * prod.price,
            sale_date=now - timedelta(days=2)
        ))
        db.commit()
        print(f"Seeded {p_name}: Prev={prev_sales}, Curr={curr_sales}, Multiplier={target_multiplier}")
        
    # STEP 5 - Run Fast Moving Agent
    print("\n--- STEP 5: RUNNING FAST MOVING AGENT ---")
    service = FastMovingAgentService(db)
    service.run_analysis()
    print("Analysis Completed.")
    
    # Audit After
    print("\n--- DATA AUDIT AFTER SEED ---")
    print(f"Assessments: {db.query(FastMovingAssessment).filter(FastMovingAssessment.status == 'ACTIVE').count()}")
    print(f"Stockout Predictions: {db.query(StockoutPrediction).count()}")
    print(f"Statistics: {db.query(FastMovingStatistic).count()}")
    
    with open('../fast_moving_data_audit.md', 'a') as f:
        f.write(f"\n## After Running Analysis\n")
        f.write(f"- Assessments (Active): {db.query(FastMovingAssessment).filter(FastMovingAssessment.status == 'ACTIVE').count()}\n")
        f.write(f"- Stockout Predictions: {db.query(StockoutPrediction).count()}\n")
        f.write(f"- Statistics Records: {db.query(FastMovingStatistic).count()}\n")

    db.close()

if __name__ == "__main__":
    main()
