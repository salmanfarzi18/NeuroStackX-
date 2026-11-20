import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    """
    CREATE TABLE IF NOT EXISTS prediction_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prediction_type VARCHAR(50) NOT NULL,
        target_entity_id VARCHAR(100) NOT NULL,
        prediction_date DATETIME NOT NULL,
        predicted_value REAL NOT NULL,
        confidence_score REAL DEFAULT 100.0,
        risk_level VARCHAR(50) DEFAULT 'Low',
        explainability TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prediction_results_type ON prediction_results(prediction_type);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prediction_results_date ON prediction_results(prediction_date);
    """,
    """
    CREATE TABLE IF NOT EXISTS prediction_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id VARCHAR(100) NOT NULL UNIQUE,
        engine_name VARCHAR(100) NOT NULL,
        predictions_generated INTEGER DEFAULT 0,
        execution_time_ms INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS supplier_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id INTEGER NOT NULL,
        delay_probability REAL DEFAULT 0.0,
        reliability_score REAL DEFAULT 100.0,
        avg_lead_time_days REAL DEFAULT 3.0,
        late_delivery_risk VARCHAR(50) DEFAULT 'Low',
        performance_score REAL DEFAULT 100.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS inventory_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        predicted_stockout_date DATETIME,
        predicted_reorder_date DATETIME,
        future_inventory_qty INTEGER DEFAULT 0,
        future_inventory_value REAL DEFAULT 0.0,
        recommended_order_qty INTEGER DEFAULT 0,
        recommended_safety_stock INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS financial_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_date DATETIME NOT NULL,
        predicted_revenue REAL DEFAULT 0.0,
        predicted_expenses REAL DEFAULT 0.0,
        predicted_gross_profit REAL DEFAULT 0.0,
        predicted_net_profit REAL DEFAULT 0.0,
        predicted_inventory_value REAL DEFAULT 0.0,
        predicted_cash_flow REAL DEFAULT 0.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS promotion_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        predicted_success_rate REAL DEFAULT 0.0,
        predicted_sales_increase_pct REAL DEFAULT 0.0,
        predicted_revenue_impact REAL DEFAULT 0.0,
        predicted_roi REAL DEFAULT 0.0,
        predicted_inventory_reduction_qty INTEGER DEFAULT 0,
        confidence_score REAL DEFAULT 100.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS expiry_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        predicted_expired_qty INTEGER DEFAULT 0,
        predicted_expired_value REAL DEFAULT 0.0,
        waste_probability REAL DEFAULT 0.0,
        recommended_clearance_date DATETIME,
        recommended_discount_pct REAL DEFAULT 0.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_date DATETIME NOT NULL,
        predicted_rack_utilization_pct REAL DEFAULT 0.0,
        predicted_warehouse_capacity_pct REAL DEFAULT 0.0,
        predicted_zone_congestion TEXT NOT NULL,
        predicted_space_needed_units INTEGER DEFAULT 0,
        predicted_future_storage_needs TEXT NOT NULL,
        predicted_worker_load REAL DEFAULT 1.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS prediction_statistics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        avg_accuracy_pct REAL DEFAULT 100.0,
        mape REAL DEFAULT 0.0,
        rmse REAL DEFAULT 0.0,
        active_alerts_count INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS what_if_scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scenario_name VARCHAR(200) NOT NULL,
        input_parameters TEXT NOT NULL,
        predicted_revenue_impact REAL DEFAULT 0.0,
        predicted_cash_flow_impact REAL DEFAULT 0.0,
        predicted_stockout_risk_products TEXT NOT NULL,
        recommendations TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS prediction_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prediction_id INTEGER NOT NULL,
        is_accurate BOOLEAN DEFAULT 1,
        actual_value REAL NOT NULL,
        user_comments TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS prediction_accuracy (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prediction_type VARCHAR(50) NOT NULL UNIQUE,
        accuracy_score REAL DEFAULT 100.0,
        sample_count INTEGER DEFAULT 0,
        last_calculated DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
]

for query in queries:
    try:
        cursor.execute(query)
        print("Migration query executed successfully.")
    except Exception as e:
        print(f"Error executing query: {e}")

conn.commit()
conn.close()
print("Migration Phase 16 completed successfully.")
