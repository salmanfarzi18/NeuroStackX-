import sqlite3
import os

db_path = os.path.join("backend", "warehouse.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# SQL statements to create new tables if they don't exist
queries = [
    """
    CREATE TABLE IF NOT EXISTS warehouse_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        decision_type VARCHAR(100) NOT NULL,
        priority VARCHAR(50) NOT NULL,
        source_agent VARCHAR(100) NOT NULL,
        title VARCHAR(200) NOT NULL,
        description VARCHAR(1000) NOT NULL,
        recommended_action VARCHAR(1000) NOT NULL,
        status VARCHAR(50) DEFAULT 'Pending',
        confidence REAL DEFAULT 1.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_incidents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        incident_type VARCHAR(100) NOT NULL,
        severity VARCHAR(50) NOT NULL,
        product_id INTEGER,
        description VARCHAR(1000) NOT NULL,
        recommended_action VARCHAR(1000) NOT NULL,
        status VARCHAR(50) DEFAULT 'Active',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_agent_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name VARCHAR(100) NOT NULL,
        execution_status VARCHAR(50) NOT NULL,
        execution_time REAL NOT NULL,
        records_processed INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_health_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        overall_score REAL NOT NULL,
        inventory_score REAL NOT NULL,
        expiry_score REAL NOT NULL,
        promotion_score REAL NOT NULL,
        vision_score REAL NOT NULL,
        demand_score REAL NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
]

for query in queries:
    try:
        cursor.execute(query)
        print("Success executing table creation query.")
    except Exception as e:
        print(f"Error: {e}")

conn.commit()
conn.close()
print("Migration Phase 13 completed successfully.")
