import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    """
    CREATE TABLE IF NOT EXISTS shared_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name VARCHAR(100) NOT NULL,
        decision TEXT NOT NULL,
        reason TEXT NOT NULL,
        confidence REAL DEFAULT 100.0,
        context TEXT,
        product_id INTEGER,
        workflow_id VARCHAR(100),
        result VARCHAR(100) DEFAULT 'Pending',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_shared_memory_agent ON shared_memory(agent_name);
    """,
    """
    CREATE TABLE IF NOT EXISTS enterprise_timeline (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        source_agent VARCHAR(100) NOT NULL,
        target_agent VARCHAR(100),
        event TEXT NOT NULL,
        priority VARCHAR(50) DEFAULT 'Medium',
        status VARCHAR(50) DEFAULT 'Completed',
        product_id INTEGER,
        workflow_id VARCHAR(100),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_enterprise_timeline_time ON enterprise_timeline(timestamp);
    """,
    """
    CREATE TABLE IF NOT EXISTS enterprise_notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message TEXT NOT NULL,
        severity VARCHAR(50) DEFAULT 'Info',
        status VARCHAR(50) DEFAULT 'Unread',
        source VARCHAR(100) NOT NULL,
        product_id INTEGER,
        workflow_id VARCHAR(100),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS agent_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name VARCHAR(100) NOT NULL UNIQUE,
        status VARCHAR(50) DEFAULT 'Idle',
        health REAL DEFAULT 100.0,
        execution_time REAL DEFAULT 0.0,
        average_response REAL DEFAULT 0.0,
        tasks_completed INTEGER DEFAULT 0,
        tasks_failed INTEGER DEFAULT 0,
        confidence REAL DEFAULT 100.0,
        last_execution DATETIME DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_agent_health_name ON agent_health(agent_name);
    """,
    """
    CREATE TABLE IF NOT EXISTS system_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        overall_health_score REAL DEFAULT 100.0,
        cpu_utilization REAL DEFAULT 0.0,
        memory_utilization REAL DEFAULT 0.0,
        disk_utilization REAL DEFAULT 0.0,
        database_status VARCHAR(50) DEFAULT 'Healthy',
        api_response_time_ms INTEGER DEFAULT 0,
        websocket_status VARCHAR(50) DEFAULT 'Online',
        scheduler_status VARCHAR(50) DEFAULT 'Running',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_system_health_date ON system_health(date);
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        performed_by VARCHAR(100) NOT NULL,
        action VARCHAR(200) NOT NULL,
        reason TEXT NOT NULL,
        input_data TEXT,
        output_data TEXT,
        confidence REAL DEFAULT 100.0,
        execution_time REAL DEFAULT 0.0,
        result VARCHAR(100) DEFAULT 'Success',
        approval_status VARCHAR(50) DEFAULT 'Approved',
        rollback_status VARCHAR(50) DEFAULT 'None',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs(performed_by);
    """,
    """
    CREATE TABLE IF NOT EXISTS enterprise_search_index (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_type VARCHAR(100) NOT NULL,
        entity_id VARCHAR(100) NOT NULL,
        search_text TEXT NOT NULL,
        metadata_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_search_index_type ON enterprise_search_index(entity_type);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_search_index_id ON enterprise_search_index(entity_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS platform_readiness (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        overall_score REAL DEFAULT 100.0,
        backend_score REAL DEFAULT 100.0,
        frontend_score REAL DEFAULT 100.0,
        database_score REAL DEFAULT 100.0,
        ai_score REAL DEFAULT 100.0,
        security_score REAL DEFAULT 100.0,
        performance_score REAL DEFAULT 100.0,
        documentation_score REAL DEFAULT 100.0,
        testing_score REAL DEFAULT 100.0,
        deployment_score REAL DEFAULT 100.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_platform_readiness_date ON platform_readiness(date);
    """,
    """
    CREATE TABLE IF NOT EXISTS knowledge_graph_nodes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        node_key VARCHAR(200) UNIQUE NOT NULL,
        node_type VARCHAR(100) NOT NULL,
        label VARCHAR(200) NOT NULL,
        properties_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_nodes_key ON knowledge_graph_nodes(node_key);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_nodes_type ON knowledge_graph_nodes(node_type);
    """,
    """
    CREATE TABLE IF NOT EXISTS knowledge_graph_edges (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_node_key VARCHAR(200) NOT NULL,
        target_node_key VARCHAR(200) NOT NULL,
        edge_type VARCHAR(100) NOT NULL,
        weight REAL DEFAULT 1.0,
        properties_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(source_node_key) REFERENCES knowledge_graph_nodes(node_key),
        FOREIGN KEY(target_node_key) REFERENCES knowledge_graph_nodes(node_key)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_edges_source ON knowledge_graph_edges(source_node_key);
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_edges_target ON knowledge_graph_edges(target_node_key);
    """,
    """
    CREATE TABLE IF NOT EXISTS activity_feed (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        event_type VARCHAR(100) NOT NULL,
        description TEXT NOT NULL,
        priority VARCHAR(50) DEFAULT 'Medium',
        source VARCHAR(100) NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_activity_feed_time ON activity_feed(timestamp);
    """,
    """
    CREATE TABLE IF NOT EXISTS data_quality_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        integrity_score REAL DEFAULT 100.0,
        duplicate_products INTEGER DEFAULT 0,
        missing_suppliers INTEGER DEFAULT 0,
        broken_foreign_keys INTEGER DEFAULT 0,
        invalid_batches INTEGER DEFAULT 0,
        incorrect_inventory INTEGER DEFAULT 0,
        orphan_records INTEGER DEFAULT 0,
        expired_sessions INTEGER DEFAULT 0,
        db_issues TEXT,
        repair_recommendations TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_data_quality_date ON data_quality_reports(date);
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
print("Migration Phase 16.5 completed successfully.")
