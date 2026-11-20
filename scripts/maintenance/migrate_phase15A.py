import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), "warehouse.db")
print(f"Connecting to database at: {os.path.abspath(db_path)}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    """
    CREATE TABLE IF NOT EXISTS iot_devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id VARCHAR(100) UNIQUE NOT NULL,
        device_name VARCHAR(100) NOT NULL,
        device_type VARCHAR(50) NOT NULL,
        mode VARCHAR(50) DEFAULT 'SIMULATION',
        status VARCHAR(50) DEFAULT 'Offline',
        firmware_version VARCHAR(50) DEFAULT '1.0.0',
        signal_strength REAL DEFAULT -50.0,
        battery_level REAL DEFAULT 100.0,
        warehouse_zone VARCHAR(100),
        rack_code VARCHAR(50),
        mac_address VARCHAR(50) UNIQUE NOT NULL,
        ip_address VARCHAR(50) DEFAULT '127.0.0.1',
        last_heartbeat DATETIME,
        last_communication DATETIME,
        error_count INTEGER DEFAULT 0,
        uptime REAL DEFAULT 0.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS rfid_tags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rfid_uid VARCHAR(100) UNIQUE NOT NULL,
        product_id INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS rfid_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rfid_uid VARCHAR(100) NOT NULL,
        device_id VARCHAR(100) NOT NULL,
        event_type VARCHAR(50) NOT NULL,
        rack_code VARCHAR(50),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sensor_readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id VARCHAR(100) NOT NULL,
        sensor_type VARCHAR(50) NOT NULL,
        value REAL NOT NULL,
        unit VARCHAR(50) NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS device_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id VARCHAR(100) NOT NULL,
        cpu_temperature REAL DEFAULT 35.0,
        packet_count INTEGER DEFAULT 0,
        packets_lost INTEGER DEFAULT 0,
        latency REAL DEFAULT 5.0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS environment_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        zone_name VARCHAR(100) NOT NULL,
        average_temperature REAL NOT NULL,
        average_humidity REAL NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS hardware_alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id VARCHAR(100) NOT NULL,
        alert_type VARCHAR(100) NOT NULL,
        severity VARCHAR(50) DEFAULT 'Warning',
        description TEXT NOT NULL,
        resolved BOOLEAN DEFAULT 0,
        resolved_at DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS simulation_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        status VARCHAR(50) DEFAULT 'Stopped',
        frequency_multiplier REAL DEFAULT 1.0,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS simulation_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type VARCHAR(100) NOT NULL,
        description TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS iot_statistics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATETIME DEFAULT CURRENT_TIMESTAMP,
        scans_per_hour INTEGER DEFAULT 0,
        avg_device_uptime REAL DEFAULT 0.0,
        avg_network_latency REAL DEFAULT 0.0,
        total_packets_count INTEGER DEFAULT 0,
        total_events_count INTEGER DEFAULT 0,
        active_alerts_count INTEGER DEFAULT 0
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS event_replay_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER,
        timestamp_offset REAL NOT NULL,
        event_type VARCHAR(100) NOT NULL,
        payload TEXT NOT NULL,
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
print("Migration Phase 15A completed successfully.")
