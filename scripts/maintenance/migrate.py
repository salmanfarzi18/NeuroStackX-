"""
SQLite Migration Script
Adds missing columns to existing tables in warehouse.db
Run this once to migrate the SQLite schema.
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "warehouse.db")

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    def column_exists(table: str, column: str) -> bool:
        cursor.execute(f"PRAGMA table_info({table})")
        return any(row[1] == column for row in cursor.fetchall())

    def table_exists(table: str) -> bool:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
        return cursor.fetchone() is not None

    migrations = []

    # 1. recommendations - add confidence_score
    if not column_exists("recommendations", "confidence_score"):
        migrations.append("ALTER TABLE recommendations ADD COLUMN confidence_score REAL DEFAULT 1.0")

    # 2. recommendations - add priority
    if not column_exists("recommendations", "priority"):
        migrations.append("ALTER TABLE recommendations ADD COLUMN priority VARCHAR(50) DEFAULT 'Medium'")

    # 3. Create inventory_recommendations table
    if not table_exists("inventory_recommendations"):
        migrations.append("""CREATE TABLE inventory_recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            current_stock INTEGER DEFAULT 0 NOT NULL,
            forecast_demand INTEGER DEFAULT 0 NOT NULL,
            safety_stock INTEGER DEFAULT 0 NOT NULL,
            recommended_order_quantity INTEGER DEFAULT 0 NOT NULL,
            inventory_health_score REAL DEFAULT 100.0,
            confidence_score REAL DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 4. Create cost_recommendations table
    if not table_exists("cost_recommendations"):
        migrations.append("""CREATE TABLE cost_recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            supplier_id INTEGER REFERENCES suppliers(id),
            selected_supplier VARCHAR(200),
            procurement_cost REAL DEFAULT 0.0,
            estimated_savings REAL DEFAULT 0.0,
            budget_status VARCHAR(100) DEFAULT 'Within Budget',
            confidence_score REAL DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 5. Create risk_assessments table
    if not table_exists("risk_assessments"):
        migrations.append("""CREATE TABLE risk_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            risk_type VARCHAR(100) NOT NULL,
            risk_level VARCHAR(50) NOT NULL,
            risk_score REAL DEFAULT 0.0,
            mitigation_plan TEXT,
            confidence_score REAL DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 6. Create promotion_recommendations table
    if not table_exists("promotion_recommendations"):
        migrations.append("""CREATE TABLE promotion_recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            recommendation_type VARCHAR(100) NOT NULL,
            recommendation_text TEXT NOT NULL,
            expected_inventory_reduction INTEGER DEFAULT 0,
            confidence_score REAL DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 7. Create agent_status table
    if not table_exists("agent_status"):
        migrations.append("""CREATE TABLE agent_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_name VARCHAR(100) NOT NULL UNIQUE,
            status VARCHAR(50) DEFAULT 'Idle',
            last_run DATETIME DEFAULT CURRENT_TIMESTAMP,
            execution_time REAL DEFAULT 0.0,
            records_processed INTEGER DEFAULT 0
        )""")

    # 8. Create agent_collaboration_logs table
    if not table_exists("agent_collaboration_logs"):
        migrations.append("""CREATE TABLE agent_collaboration_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER REFERENCES products(id),
            source_agent VARCHAR(100) NOT NULL,
            target_agent VARCHAR(100) NOT NULL,
            shared_data TEXT,
            collaboration_reason TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 9. Create executive_conflicts table
    if not table_exists("executive_conflicts"):
        migrations.append("""CREATE TABLE executive_conflicts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            conflict_type VARCHAR(100) NOT NULL,
            agents_involved VARCHAR(200) NOT NULL,
            conflict_description TEXT NOT NULL,
            resolution TEXT NOT NULL,
            resolution_confidence REAL DEFAULT 1.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 10. Create executive_decisions table
    if not table_exists("executive_decisions"):
        migrations.append("""CREATE TABLE executive_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            decision_type VARCHAR(100) NOT NULL,
            final_decision TEXT NOT NULL,
            decision_reason TEXT NOT NULL,
            executive_score REAL DEFAULT 0.0,
            confidence_score REAL DEFAULT 1.0,
            priority VARCHAR(50) DEFAULT 'Medium',
            status VARCHAR(50) DEFAULT 'Pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 11. Create executive_knowledge_base table
    if not table_exists("executive_knowledge_base"):
        migrations.append("""CREATE TABLE executive_knowledge_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            decision_id INTEGER NOT NULL REFERENCES executive_decisions(id),
            outcome TEXT,
            success_score REAL DEFAULT 0.0,
            business_impact TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # 12. Create executive_simulations table
    if not table_exists("executive_simulations"):
        migrations.append("""CREATE TABLE executive_simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            scenario_name VARCHAR(100) NOT NULL,
            expected_revenue REAL DEFAULT 0.0,
            expected_cost REAL DEFAULT 0.0,
            risk_level VARCHAR(50) NOT NULL,
            inventory_health REAL DEFAULT 100.0,
            recommendation TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    # ==================== MONTH 6 TABLES ====================
    if not table_exists("platform_settings"):
        migrations.append("""CREATE TABLE platform_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_key VARCHAR(100) UNIQUE NOT NULL,
            setting_value VARCHAR(255) NOT NULL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")
        # Insert defaults
        migrations.append("INSERT INTO platform_settings (setting_key, setting_value) VALUES ('autonomous_mode', 'MANUAL')")
        migrations.append("INSERT INTO platform_settings (setting_key, setting_value) VALUES ('ai_provider', 'MOCK')")

    if not table_exists("procurement_plans"):
        migrations.append("""CREATE TABLE procurement_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id),
            supplier_id INTEGER REFERENCES suppliers(id),
            quantity INTEGER NOT NULL,
            expected_cost REAL DEFAULT 0.0,
            expected_delivery_date DATETIME,
            priority VARCHAR(50) DEFAULT 'Medium',
            procurement_risk VARCHAR(50) DEFAULT 'Low',
            executive_decision_id INTEGER REFERENCES executive_decisions(id),
            status VARCHAR(50) DEFAULT 'Pending',
            explanation TEXT,
            confidence_score REAL DEFAULT 1.0,
            expected_savings REAL DEFAULT 0.0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    if not table_exists("generated_reports"):
        migrations.append("""CREATE TABLE generated_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type VARCHAR(100) NOT NULL,
            report_name VARCHAR(200) NOT NULL,
            generated_by VARCHAR(100) NOT NULL,
            generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            file_path VARCHAR(500) NOT NULL,
            status VARCHAR(50) DEFAULT 'Completed'
        )""")

    if not table_exists("warehouse_intelligence_history"):
        migrations.append("""CREATE TABLE warehouse_intelligence_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            score REAL NOT NULL,
            inventory_score REAL NOT NULL,
            forecast_score REAL NOT NULL,
            risk_score REAL NOT NULL,
            cost_score REAL NOT NULL,
            procurement_score REAL NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    if not table_exists("insights_of_the_day"):
        migrations.append("""CREATE TABLE insights_of_the_day (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            insight_text TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")

    if not migrations:
        print("Database already up to date. No migrations needed.")
        conn.close()
        return

    print(f"Applying {len(migrations)} migration(s)...")
    for sql in migrations:
        print(f"  Running: {sql[:80]}...")
        cursor.execute(sql)

    conn.commit()
    conn.close()
    print("Migration complete!")

if __name__ == "__main__":
    migrate()
