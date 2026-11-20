import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Enable foreign keys
cursor.execute("PRAGMA foreign_keys = ON;")

def add_column_if_not_exists(table_name, column_def):
    cursor.execute(f"PRAGMA table_info({table_name});")
    columns = [col[1] for col in cursor.fetchall()]
    col_name = column_def.split()[0]
    if col_name not in columns:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_def};")
        print(f"Added column {col_name} to {table_name}.")
    else:
        print(f"Column {col_name} already exists in {table_name}.")

# 1. Create warehouse_networks table
cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_networks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    network_name VARCHAR(100) UNIQUE NOT NULL,
    description VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# 2. Create warehouses table
cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    network_id INTEGER REFERENCES warehouse_networks(id),
    name VARCHAR(100) UNIQUE NOT NULL,
    location VARCHAR(200) NOT NULL,
    status VARCHAR(50) DEFAULT 'Active',
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

# 3. Alter existing tables to add warehouse_id column defaulting to 1 (Chennai/Default)
# First we ensure warehouses has ID 1 seeded so foreign keys don't fail if we enforce them.
cursor.execute("INSERT OR IGNORE INTO warehouse_networks (id, network_name, description) VALUES (1, 'South India Cluster', 'Southern Region Network');")
cursor.execute("INSERT OR IGNORE INTO warehouses (id, network_id, name, location, status, latitude, longitude) VALUES (1, 1, 'Chennai Warehouse', 'Chennai, Tamil Nadu', 'Active', 13.0827, 80.2707);")

add_column_if_not_exists("warehouse_zones", "warehouse_id INTEGER DEFAULT 1")
add_column_if_not_exists("warehouse_racks", "warehouse_id INTEGER DEFAULT 1")
add_column_if_not_exists("inventory", "warehouse_id INTEGER DEFAULT 1")
add_column_if_not_exists("iot_devices", "warehouse_id INTEGER DEFAULT 1")

# 4. Create remaining Phase 17 tables
cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_transfer_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    destination_warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    status VARCHAR(50) DEFAULT 'Pending_Approval',
    requested_by VARCHAR(100) NOT NULL,
    approved_by VARCHAR(100),
    urgency VARCHAR(50) DEFAULT 'Medium',
    shipping_cost REAL DEFAULT 0.0,
    estimated_hours REAL DEFAULT 0.0,
    distance_km REAL DEFAULT 0.0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_transfer_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transfer_id INTEGER REFERENCES warehouse_transfer_requests(id) NOT NULL,
    product_id INTEGER REFERENCES products(id) NOT NULL,
    quantity INTEGER NOT NULL,
    status VARCHAR(50) DEFAULT 'Pending'
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    destination_warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    distance_km REAL NOT NULL,
    estimated_hours REAL NOT NULL,
    transit_cost REAL NOT NULL,
    UNIQUE(source_warehouse_id, destination_warehouse_id)
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_capacity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    rack_capacity INTEGER DEFAULT 1000,
    rack_utilization INTEGER DEFAULT 0,
    volume_capacity INTEGER DEFAULT 5000,
    volume_utilization INTEGER DEFAULT 0
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    revenue REAL DEFAULT 0.0,
    expenses REAL DEFAULT 0.0,
    efficiency_score REAL DEFAULT 100.0,
    worker_productivity REAL DEFAULT 100.0
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_forecasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    product_id INTEGER REFERENCES products(id) NOT NULL,
    prediction_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    horizon VARCHAR(50) NOT NULL,
    predicted_demand REAL NOT NULL
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    overall_health_score REAL DEFAULT 100.0,
    inventory_score REAL DEFAULT 100.0,
    expiry_score REAL DEFAULT 100.0,
    promotion_score REAL DEFAULT 100.0,
    vision_score REAL DEFAULT 100.0,
    iot_score REAL DEFAULT 100.0
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_performance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    kpi_score REAL DEFAULT 100.0,
    accuracy_rate REAL DEFAULT 100.0,
    delivery_rate REAL DEFAULT 100.0
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_network_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    source_warehouse_id INTEGER REFERENCES warehouses(id),
    target_warehouse_id INTEGER REFERENCES warehouses(id)
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_network_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    severity VARCHAR(50) DEFAULT 'Info',
    message TEXT NOT NULL,
    warehouse_id INTEGER REFERENCES warehouses(id),
    resolved BOOLEAN DEFAULT 0
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_sync_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    warehouse_id INTEGER REFERENCES warehouses(id) NOT NULL,
    sync_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) DEFAULT 'Success'
);
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS warehouse_optimization_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    warehouse_id INTEGER REFERENCES warehouses(id),
    optimization_type VARCHAR(100) NOT NULL,
    recommendation TEXT NOT NULL,
    savings_impact REAL DEFAULT 0.0
);
""")

# 5. Seed extra networks and warehouses
cursor.execute("INSERT OR IGNORE INTO warehouse_networks (id, network_name, description) VALUES (2, 'North India Cluster', 'Northern Region Network');")

warehouses_seed = [
    (2, 1, "Bangalore Warehouse", "Bangalore, Karnataka", "Active", 12.9716, 77.5946),
    (3, 1, "Hyderabad Warehouse", "Hyderabad, Telangana", "Active", 17.3850, 78.4867),
    (4, 2, "Delhi Warehouse", "Delhi, NCR", "Active", 28.7041, 77.1025),
    (5, 1, "Coimbatore Warehouse", "Coimbatore, Tamil Nadu", "Active", 11.0168, 76.9558),
    (6, 1, "Salem Warehouse", "Salem, Tamil Nadu", "Active", 11.6643, 78.1460)
]

for wh in warehouses_seed:
    cursor.execute("INSERT OR IGNORE INTO warehouses (id, network_id, name, location, status, latitude, longitude) VALUES (?, ?, ?, ?, ?, ?, ?);", wh)

# 6. Seed routes between warehouses
routes_seed = [
    (1, 2, 350.0, 6.0, 525.0),
    (2, 1, 350.0, 6.0, 525.0),
    (1, 3, 630.0, 11.0, 945.0),
    (3, 1, 630.0, 11.0, 945.0),
    (1, 5, 510.0, 9.0, 765.0),
    (5, 1, 510.0, 9.0, 765.0),
    (1, 6, 340.0, 6.0, 510.0),
    (6, 1, 340.0, 6.0, 510.0),
    (2, 3, 570.0, 10.0, 855.0),
    (3, 2, 570.0, 10.0, 855.0),
    (2, 5, 360.0, 7.0, 540.0),
    (5, 2, 360.0, 7.0, 540.0),
    (2, 6, 200.0, 4.0, 300.0),
    (6, 2, 200.0, 4.0, 300.0),
    (3, 5, 930.0, 16.0, 1395.0),
    (5, 3, 930.0, 16.0, 1395.0),
    (3, 6, 770.0, 13.0, 1155.0),
    (6, 3, 770.0, 13.0, 1155.0),
    (5, 6, 170.0, 3.0, 255.0),
    (6, 5, 170.0, 3.0, 255.0),
    (4, 1, 2200.0, 38.0, 3300.0),
    (1, 4, 2200.0, 38.0, 3300.0),
    (4, 2, 2100.0, 36.0, 3150.0),
    (2, 4, 2100.0, 36.0, 3150.0),
    (4, 3, 1500.0, 26.0, 2250.0),
    (3, 4, 1500.0, 26.0, 2250.0)
]

for rt in routes_seed:
    cursor.execute("INSERT OR IGNORE INTO warehouse_routes (source_warehouse_id, destination_warehouse_id, distance_km, estimated_hours, transit_cost) VALUES (?, ?, ?, ?, ?);", rt)

conn.commit()
conn.close()
print("Migration Phase 17 completed successfully.")
