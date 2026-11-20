import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at {db_path}...")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    """
    CREATE TABLE IF NOT EXISTS warehouse_racks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rack_code VARCHAR(100) UNIQUE NOT NULL,
        rack_name VARCHAR(100) NOT NULL,
        zone VARCHAR(100) NOT NULL,
        capacity INTEGER NOT NULL DEFAULT 100,
        current_utilization INTEGER NOT NULL DEFAULT 0,
        utilization_percentage REAL NOT NULL DEFAULT 0.0,
        health_score REAL NOT NULL DEFAULT 100.0,
        status VARCHAR(100) NOT NULL DEFAULT 'HEALTHY',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS rack_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rack_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        batch_id INTEGER,
        quantity INTEGER NOT NULL DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(rack_id) REFERENCES warehouse_racks(id),
        FOREIGN KEY(product_id) REFERENCES products(id),
        FOREIGN KEY(batch_id) REFERENCES product_batches(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_zones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        zone_name VARCHAR(100) UNIQUE NOT NULL,
        zone_type VARCHAR(100) NOT NULL,
        capacity INTEGER NOT NULL DEFAULT 1000,
        utilization INTEGER NOT NULL DEFAULT 0,
        utilization_percentage REAL NOT NULL DEFAULT 0.0,
        health_score REAL NOT NULL DEFAULT 100.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS digital_twin_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type VARCHAR(100) NOT NULL,
        description VARCHAR(1000) NOT NULL,
        severity VARCHAR(50) NOT NULL,
        rack_id INTEGER,
        product_id INTEGER,
        zone_id INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(rack_id) REFERENCES warehouse_racks(id),
        FOREIGN KEY(product_id) REFERENCES products(id),
        FOREIGN KEY(zone_id) REFERENCES warehouse_zones(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_health_statistics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        warehouse_health_score REAL NOT NULL DEFAULT 100.0,
        inventory_accuracy REAL NOT NULL DEFAULT 100.0,
        rack_utilization REAL NOT NULL DEFAULT 0.0,
        zone_utilization REAL NOT NULL DEFAULT 0.0,
        space_efficiency REAL NOT NULL DEFAULT 100.0,
        picking_efficiency REAL NOT NULL DEFAULT 100.0,
        cost_impact REAL NOT NULL DEFAULT 0.0,
        optimization_savings REAL NOT NULL DEFAULT 0.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
]

for query in queries:
    try:
        cursor.execute(query)
        print("Executed table creation query successfully.")
    except Exception as e:
        print(f"Error executing query: {e}")

conn.commit()
conn.close()
print("Digital Twin database tables migrated successfully.")
