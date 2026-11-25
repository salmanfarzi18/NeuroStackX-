import sys
import os
from datetime import datetime, timedelta
from decimal import Decimal
import random

# Adjust path to import app modules correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models import models

def seed_db():
    from app.core.config import settings
    if settings.is_production:
        raise RuntimeError("The development seed cannot run in production.")
    print("Initializing database schema...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    try:
        # Check if users already exist to avoid double seeding
        if db.query(models.User).first() is not None:
            print("Database already contains data. Seeding skipped.")
            return

        print("Seeding Users...")
        # Password hashes for AdminPass123, ManagerPass123, StaffPass123
        admin_pwd = get_password_hash("AdminPass123")
        manager_pwd = get_password_hash("ManagerPass123")
        staff_pwd = get_password_hash("StaffPass123")
        
        users = [
            models.User(username="admin", email="admin@warehouse.com", hashed_password=admin_pwd, role="admin"),
            models.User(username="manager", email="manager@warehouse.com", hashed_password=manager_pwd, role="manager"),
            models.User(username="staff", email="staff@warehouse.com", hashed_password=staff_pwd, role="staff"),
        ]
        db.add_all(users)
        db.commit()

        print("Seeding Suppliers...")
        suppliers = [
            models.Supplier(name="Global Logistics Ltd", contact_name="Alice Green", email="alice@globallogistics.com", phone="1-800-555-0199", address="100 Shipping Way, Chicago, IL"),
            models.Supplier(name="Food Distributors Corp", contact_name="Bob Miller", email="bob@fooddist.com", phone="1-800-555-0155", address="250 Grain Blvd, Minneapolis, MN"),
            models.Supplier(name="Beverage Supplies Inc", contact_name="Clara Croft", email="clara@bevsupplies.com", phone="1-800-555-0177", address="50 Cola Dr, Atlanta, GA"),
            models.Supplier(name="Electronics Solutions Co", contact_name="David Vance", email="david@elecsolve.com", phone="1-800-555-0188", address="77 Silicon Ave, San Jose, CA"),
        ]
        db.add_all(suppliers)
        db.commit()

        # Fetch supplier ids
        sup_logistics = db.query(models.Supplier).filter_by(name="Global Logistics Ltd").first()
        sup_food = db.query(models.Supplier).filter_by(name="Food Distributors Corp").first()
        sup_bev = db.query(models.Supplier).filter_by(name="Beverage Supplies Inc").first()
        sup_elec = db.query(models.Supplier).filter_by(name="Electronics Solutions Co").first()

        print("Seeding Products & Inventory...")
        # We specify products matching our business case scenarios:
        # 1. Rice: Current stock = 2, sales trend increasing -> low stock alert
        # 2. Chocolate Box: Current stock = 500, sales 2 per week -> slow moving alert
        # 3. Soft Drink: Sales last week = 100, this week = 300 -> fast moving alert
        # 4. Premium Coffee: Current stock = 28, reorder = 30 -> low stock alert
        # 5. Smart Thermostat: High margin electronics
        products_data = [
            {"name": "Rice (10kg Bag)", "sku": "FOOD-RIC-10K", "description": "Long-grain white rice", "category": "Grains", "price": Decimal("25.00"), "supplier_id": sup_food.id, "stock": 2, "reorder": 20},
            {"name": "Premium Chocolate Box", "sku": "SNACK-CHOC-BOX", "description": "Assorted fine chocolates", "category": "Snacks", "price": Decimal("15.00"), "supplier_id": sup_logistics.id, "stock": 500, "reorder": 10},
            {"name": "Soft Drink (Pack of 24)", "sku": "BEV-COLA-24", "description": "Classic carbonated beverage cans", "category": "Beverages", "price": Decimal("12.50"), "supplier_id": sup_bev.id, "stock": 400, "reorder": 50},
            {"name": "Premium Coffee Beans (1kg)", "sku": "BEV-COF-1K", "description": "Arabica whole bean coffee", "category": "Beverages", "price": Decimal("18.50"), "supplier_id": sup_bev.id, "stock": 28, "reorder": 30},
            {"name": "Smart Thermostat", "sku": "ELEC-SMART-TERM", "description": "Wi-Fi enabled energy-saving thermostat", "category": "Electronics", "price": Decimal("120.00"), "supplier_id": sup_elec.id, "stock": 45, "reorder": 10},
            {"name": "Organic Honey (500g)", "sku": "FOOD-HON-500", "description": "Pure raw blossom honey", "category": "Grains", "price": Decimal("9.99"), "supplier_id": sup_food.id, "stock": 80, "reorder": 15},
        ]

        for p_info in products_data:
            product = models.Product(
                name=p_info["name"],
                sku=p_info["sku"],
                description=p_info["description"],
                category=p_info["category"],
                price=p_info["price"],
                supplier_id=p_info["supplier_id"]
            )
            db.add(product)
            db.commit()
            db.refresh(product)
            
            # Create inventory record
            inventory = models.Inventory(
                product_id=product.id,
                quantity_on_hand=p_info["stock"],
                reorder_point=p_info["reorder"]
            )
            db.add(inventory)
            db.commit()

        # Fetch product instances
        p_rice = db.query(models.Product).filter_by(sku="FOOD-RIC-10K").first()
        p_choc = db.query(models.Product).filter_by(sku="SNACK-CHOC-BOX").first()
        p_cola = db.query(models.Product).filter_by(sku="BEV-COLA-24").first()
        p_coffee = db.query(models.Product).filter_by(sku="BEV-COF-1K").first()
        p_term = db.query(models.Product).filter_by(sku="ELEC-SMART-TERM").first()
        p_honey = db.query(models.Product).filter_by(sku="FOOD-HON-500").first()

        print("Seeding Sales (Last 6 Months Trend)...")
        # Generate sales history
        # Cola: Fast moving (huge volume this week vs last week)
        # Choc: Slow moving (only 2 units sold per week)
        # Rice: Increasing sales trend (20 bags sold last month, 40 bags this month, etc.)
        today = datetime.utcnow()
        sales_to_add = []
        
        # Historical months sales
        for month_offset in range(6, -1, -1):
            base_date = today - timedelta(days=30 * month_offset)
            
            # Rice: increasing sales
            rice_sales_volume = (6 - month_offset) * 12 + random.randint(1, 5)
            for _ in range(rice_sales_volume):
                sale_date = base_date + timedelta(days=random.randint(0, 28))
                qty = random.randint(1, 3)
                sales_to_add.append(models.Sale(
                    product_id=p_rice.id,
                    quantity=qty,
                    unit_price=p_rice.price,
                    total_price=p_rice.price * qty,
                    sale_date=sale_date
                ))
            
            # Chocolate: static slow moving sales (2 units per week, approx 8 units per month)
            for week in range(4):
                sale_date = base_date + timedelta(days=week * 7 + random.randint(0, 3))
                qty = 2
                sales_to_add.append(models.Sale(
                    product_id=p_choc.id,
                    quantity=qty,
                    unit_price=p_choc.price,
                    total_price=p_choc.price * qty,
                    sale_date=sale_date
                ))
            
            # Soft Drink: Fast moving (huge surge in the current month)
            # Normal months: 50 cans. Last month: 100 cans. Current month: 300 cans.
            cola_sales_volume = 40 + random.randint(10, 20)
            if month_offset == 1:
                cola_sales_volume = 120
            elif month_offset == 0:
                cola_sales_volume = 320
                
            for _ in range(cola_sales_volume):
                sale_date = base_date + timedelta(days=random.randint(0, 28))
                # Add sales mostly during current month
                qty = random.randint(2, 6)
                sales_to_add.append(models.Sale(
                    product_id=p_cola.id,
                    quantity=qty,
                    unit_price=p_cola.price,
                    total_price=p_cola.price * qty,
                    sale_date=sale_date
                ))
                
            # Premium Coffee: steady sales
            for _ in range(12):
                sale_date = base_date + timedelta(days=random.randint(0, 28))
                qty = random.randint(1, 2)
                sales_to_add.append(models.Sale(
                    product_id=p_coffee.id,
                    quantity=qty,
                    unit_price=p_coffee.price,
                    total_price=p_coffee.price * qty,
                    sale_date=sale_date
                ))

            # Smart Thermostat: occasional premium sales
            for _ in range(3):
                sale_date = base_date + timedelta(days=random.randint(0, 28))
                qty = 1
                sales_to_add.append(models.Sale(
                    product_id=p_term.id,
                    quantity=qty,
                    unit_price=p_term.price,
                    total_price=p_term.price * qty,
                    sale_date=sale_date
                ))

        db.add_all(sales_to_add)
        db.commit()

        print("Seeding Expenses...")
        expenses_to_add = []
        for month_offset in range(6, -1, -1):
            base_date = today - timedelta(days=30 * month_offset)
            
            # Monthly Rent
            expenses_to_add.append(models.Expense(
                category="rent", amount=Decimal("2000.00"), 
                expense_date=base_date + timedelta(days=1), description="Warehouse facility lease"
            ))
            # Monthly Utilities (higher in summer/winter)
            utils = 450 + 200 * random.random()
            expenses_to_add.append(models.Expense(
                category="utilities", amount=Decimal(f"{utils:.2f}"), 
                expense_date=base_date + timedelta(days=5), description="Electricity, heating, water"
            ))
            # Monthly Labor
            expenses_to_add.append(models.Expense(
                category="labor", amount=Decimal("3500.00"), 
                expense_date=base_date + timedelta(days=28), description="Staff payroll and labor contract"
            ))
            # Procurement expense (fluctuating)
            proc_amount = 3000 + 4000 * random.random()
            expenses_to_add.append(models.Expense(
                category="procurement", amount=Decimal(f"{proc_amount:.2f}"), 
                expense_date=base_date + timedelta(days=15), description="Supplier inventory replenishment"
            ))

        db.add_all(expenses_to_add)
        db.commit()

        print("Seeding AI Forecasts...")
        forecasts = [
            models.Forecast(product_id=p_rice.id, forecast_date=today + timedelta(days=7), forecasted_quantity=100, confidence_score=0.92, agent_id="demand_agent"),
            models.Forecast(product_id=p_cola.id, forecast_date=today + timedelta(days=7), forecasted_quantity=450, confidence_score=0.88, agent_id="demand_agent"),
            models.Forecast(product_id=p_choc.id, forecast_date=today + timedelta(days=14), forecasted_quantity=8, confidence_score=0.95, agent_id="demand_agent"),
            models.Forecast(product_id=p_coffee.id, forecast_date=today + timedelta(days=7), forecasted_quantity=45, confidence_score=0.85, agent_id="demand_agent"),
        ]
        db.add_all(forecasts)
        db.commit()

        print("Seeding AI Recommendations...")
        recommendations = [
            models.Recommendation(
                product_id=p_rice.id,
                type="low_stock",
                title="Critical Stock Replenishment Required",
                description="Stock is down to 2 Units. Sales trend shows a 120% increase month-over-month. Demand Agent predicts 100 units needed next week. Recommend reordering 120 bags.",
                action_status="pending",
                impact_score=0.95,
                agent_id="inventory_agent"
            ),
            models.Recommendation(
                product_id=p_cola.id,
                type="fast_moving",
                title="Accelerate Soft Drink Procurement",
                description="Soft Drink sales spiked from 100 to 300 packages this week. Current stock is 400. Demand Agent forecasts sales of 450 next week. Risk of stock-out is high. Reordering 200 units recommended.",
                action_status="pending",
                impact_score=0.89,
                agent_id="procurement_agent"
            ),
            models.Recommendation(
                product_id=p_choc.id,
                type="slow_moving",
                title="Slow-Moving Inventory Promotion",
                description="Premium Chocolate Box sales are steady at only 2 units per week. Warehouse holds 500 units (representing a holding overhead of $300/month). Recommendation: Launch 25% discount campaign or bundle with Coffee to liquidate stock.",
                action_status="pending",
                impact_score=0.65,
                agent_id="slow_moving_agent"
            ),
            models.Recommendation(
                product_id=p_coffee.id,
                type="low_stock",
                title="Coffee Beans Stock Alert",
                description="Coffee beans stock (28 units) is below the safety threshold (30 units). Demand Agent forecasts 45 units for next week. Procurement recommends ordering 50 units.",
                action_status="pending",
                impact_score=0.72,
                agent_id="inventory_agent"
            )
        ]
        db.add_all(recommendations)
        db.commit()

        print("Seeding Promotion History for ML...")
        promo_campaigns = []
        promo_performances = []
        for p in [p_rice, p_choc, p_cola, p_coffee]:
            # Generate 3 past campaigns for each
            for i in range(1, 4):
                c = models.PromotionCampaign(
                    product_id=p.id,
                    campaign_name=f"Historic Promo {i} for {p.name}",
                    campaign_type="discount",
                    discount_percentage=10.0 * i,
                    start_date=today - timedelta(days=30 * i),
                    end_date=today - timedelta(days=30 * i - 7),
                    status="COMPLETED",
                    priority_level="Medium"
                )
                promo_campaigns.append(c)
        
        db.add_all(promo_campaigns)
        db.commit()

        # Re-query to get IDs
        saved_campaigns = db.query(models.PromotionCampaign).all()
        for c in saved_campaigns:
            rev_before = float(c.product.price) * random.randint(10, 50)
            rev_after = rev_before * (1.2 + random.random()) # 20% to 120% increase
            perf = models.PromotionPerformance(
                campaign_id=c.id,
                product_id=c.product_id,
                sales_before=int(rev_before / float(c.product.price)),
                sales_after=int(rev_after / float(c.product.price)),
                inventory_before=100,
                inventory_after=100 - int(rev_after / float(c.product.price)),
                revenue_before=rev_before,
                revenue_after=rev_after,
                effectiveness_score=random.randint(40, 95)
            )
            promo_performances.append(perf)
            
        db.add_all(promo_performances)
        db.commit()

        print("Seeding Agent Decisions...")
        decisions = [
            models.AgentDecision(
                decision_type="procure",
                summary="Procure 120 units of Rice (10kg Bag) from Food Distributors Corp. Net price estimated: $3,000. Delivery delay calculated: 3 days with low risk.",
                raw_payload='{"product_id": 1, "quantity": 120, "supplier_id": 2, "cost": 3000.0, "risk_score": 0.1}',
                status="pending_review"
            ),
            models.AgentDecision(
                decision_type="bundle_promo",
                summary="Bundle Chocolate Box with Coffee Beans. 15% combined discount applied. Estimated to clear 100 units of chocolate in 30 days.",
                raw_payload='{"products": [2, 4], "discount": 0.15, "target_reduction": 100}',
                status="pending_review"
            )
        ]
        db.add_all(decisions)
        db.commit()

        print("Database seeded successfully!")

    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
