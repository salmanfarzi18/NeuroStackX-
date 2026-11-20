"""
Phase 17 Inventory Migration:
- Removes UNIQUE constraint on product_id (blocking multi-warehouse inventory)
- Ensures warehouse_id and reserved_quantity columns exist
- Preserves all existing data
"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
conn.execute("PRAGMA foreign_keys = OFF")
c = conn.cursor()

# Check current columns
c.execute("PRAGMA table_info(inventory)")
cols = {row[1]: row for row in c.fetchall()}
print("Current columns:", list(cols.keys()))

# Step 1: Recreate inventory without UNIQUE(product_id), preserving all data
c.execute("""
CREATE TABLE IF NOT EXISTS inventory_new (
    id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    warehouse_id INTEGER DEFAULT 1,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0,
    reserved_quantity INTEGER DEFAULT 0,
    reorder_point INTEGER NOT NULL DEFAULT 10,
    last_updated DATETIME,
    PRIMARY KEY (id),
    FOREIGN KEY(product_id) REFERENCES products (id)
)
""")

# Copy all existing inventory data into the new table
c.execute("""
INSERT INTO inventory_new (id, product_id, warehouse_id, quantity_on_hand, reserved_quantity, reorder_point, last_updated)
SELECT 
    id,
    product_id,
    COALESCE(warehouse_id, 1),
    quantity_on_hand,
    COALESCE(reserved_quantity, 0),
    reorder_point,
    last_updated
FROM inventory
""")
print("Copied existing inventory rows to inventory_new")

# Drop old table and rename
c.execute("DROP TABLE inventory")
c.execute("ALTER TABLE inventory_new RENAME TO inventory")

# Recreate the index on id
c.execute("CREATE INDEX IF NOT EXISTS ix_inventory_id ON inventory (id)")
print("Recreated inventory table without UNIQUE(product_id) constraint")

# Verify
c.execute("SELECT COUNT(*) FROM inventory")
count = c.fetchone()[0]
c.execute("PRAGMA table_info(inventory)")
new_cols = [row[1] for row in c.fetchall()]
print(f"Rows preserved: {count}")
print(f"New columns: {new_cols}")

conn.commit()
conn.execute("PRAGMA foreign_keys = ON")
conn.close()
print("Migration complete.")
