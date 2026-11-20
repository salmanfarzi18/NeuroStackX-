import os
import sys
import sqlite3
from datetime import datetime, timedelta

# Append backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine
from app.models.models import Base, Supplier, Product, Inventory, ProductBatch, VisionProductMapping, VisionDetection

def run():
    print("Migrating schema...")
    # Add columns to vision_detections if they don't exist
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'warehouse.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    try:
        c.execute("ALTER TABLE vision_detections ADD COLUMN batch_number VARCHAR(100)")
    except Exception as e:
        print("Column batch_number already exists or error:", e)
    try:
        c.execute("ALTER TABLE vision_detections ADD COLUMN status VARCHAR(50)")
    except Exception as e:
        print("Column status already exists or error:", e)
    conn.commit()
    conn.close()

    # Create new tables
    Base.metadata.create_all(bind=engine)
    print("Schema updated.")

    db = SessionLocal()
    
    # 1. Supplier
    supplier = db.query(Supplier).first()
    if not supplier:
        supplier = Supplier(name="Global Snacks Inc", contact_name="John Doe", email="john@globalsnacks.com", phone="555-0192")
        db.add(supplier)
        db.commit()
        db.refresh(supplier)

    # 2. Product
    product = db.query(Product).filter(Product.name == "JimJam").first()
    if not product:
        print("Creating Product 'JimJam'...")
        product = Product(
            name="JimJam",
            sku="JIMJAM001",
            category="Biscuits",
            price=10.00,
            supplier_id=supplier.id
        )
        db.add(product)
        db.commit()
        db.refresh(product)
    else:
        print("Product 'JimJam' already exists.")

    # 3. Inventory
    inventory = db.query(Inventory).filter(Inventory.product_id == product.id).first()
    if not inventory:
        print("Creating Inventory for 'JimJam'...")
        inventory = Inventory(
            product_id=product.id,
            quantity_on_hand=50,
            reorder_point=20
        )
        db.add(inventory)
        db.commit()
    else:
        # Reset stock to 50 for testing
        inventory.quantity_on_hand = 50
        db.commit()

    # 4. Product Batch
    batch = db.query(ProductBatch).filter(ProductBatch.product_id == product.id, ProductBatch.batch_number == "JJ2026A").first()
    if not batch:
        print("Creating ProductBatch 'JJ2026A'...")
        batch = ProductBatch(
            product_id=product.id,
            supplier_id=supplier.id,
            barcode="8901234567890",
            batch_number="JJ2026A",
            quantity=50,
            remaining_quantity=50,
            manufacturing_date=datetime.utcnow() - timedelta(days=30),
            expiry_date=datetime.utcnow() + timedelta(days=180),
            status="ACTIVE"
        )
        db.add(batch)
        db.commit()
    
    # 5. Vision Product Mapping
    mapping = db.query(VisionProductMapping).filter(VisionProductMapping.yolo_label == "jimjam").first()
    if not mapping:
        print("Creating VisionProductMapping 'jimjam' -> JimJam Product ID...")
        mapping = VisionProductMapping(
            yolo_label="jimjam",
            product_id=product.id,
            confidence_threshold=0.50
        )
        db.add(mapping)
        db.commit()
    else:
        mapping.product_id = product.id
        db.commit()
        print("VisionProductMapping 'jimjam' already exists.")

    db.close()
    print("Database seeding completed.")

if __name__ == "__main__":
    run()
