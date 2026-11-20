import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    """
    CREATE TABLE IF NOT EXISTS orchestrator_agent_registry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name VARCHAR(100) UNIQUE NOT NULL,
        status VARCHAR(50) DEFAULT 'Idle',
        health REAL DEFAULT 100.0,
        last_run DATETIME,
        average_execution_time REAL DEFAULT 0.0,
        success_rate REAL DEFAULT 100.0,
        current_task VARCHAR(200),
        queue_size INTEGER DEFAULT 0,
        total_runs INTEGER DEFAULT 0,
        successful_runs INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestrator_workflows (
        id VARCHAR(100) PRIMARY KEY,
        template_name VARCHAR(100) NOT NULL,
        trigger_event VARCHAR(100) NOT NULL,
        status VARCHAR(50) DEFAULT 'Pending',
        started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        finished_at DATETIME,
        execution_steps TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestrator_task_queue (
        id VARCHAR(100) PRIMARY KEY,
        workflow_id VARCHAR(100) NOT NULL,
        agent_name VARCHAR(100) NOT NULL,
        priority VARCHAR(50) DEFAULT 'Medium',
        status VARCHAR(50) DEFAULT 'queued',
        retry_count INTEGER DEFAULT 0,
        max_retries INTEGER DEFAULT 3,
        started_at DATETIME,
        finished_at DATETIME,
        error_message TEXT,
        payload TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(workflow_id) REFERENCES orchestrator_workflows(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestrator_approvals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workflow_id VARCHAR(100),
        task_id VARCHAR(100),
        action_type VARCHAR(100) NOT NULL,
        entity_id INTEGER,
        summary TEXT NOT NULL,
        payload TEXT,
        status VARCHAR(50) DEFAULT 'Pending',
        created_by VARCHAR(100) DEFAULT 'orchestrator',
        approved_by_id INTEGER,
        approved_at DATETIME,
        rejection_reason TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(workflow_id) REFERENCES orchestrator_workflows(id),
        FOREIGN KEY(task_id) REFERENCES orchestrator_task_queue(id),
        FOREIGN KEY(approved_by_id) REFERENCES users(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orchestrator_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name VARCHAR(100) NOT NULL,
        action_type VARCHAR(100) NOT NULL,
        summary TEXT NOT NULL,
        outcome VARCHAR(100),
        impact_score REAL DEFAULT 0.0,
        duration REAL DEFAULT 0.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
]

for query in queries:
    try:
        cursor.execute(query)
        print("Table query executed successfully.")
    except Exception as e:
        print(f"Error executing query: {e}")

conn.commit()
conn.close()
print("Migration Phase 14 completed successfully.")
