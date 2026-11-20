import sqlite3

def migrate():
    conn = sqlite3.connect('warehouse.db')
    cursor = conn.cursor()
    columns = [
        ('remaining_quantity', 'INTEGER NOT NULL DEFAULT 0'),
        ('is_promoted', 'BOOLEAN DEFAULT 0'),
        ('promotion_id', 'INTEGER'),
        ('expiry_alert_sent', 'BOOLEAN DEFAULT 0')
    ]
    for col_name, col_type in columns:
        try:
            cursor.execute(f'ALTER TABLE product_batches ADD COLUMN {col_name} {col_type};')
            print(f"Added {col_name}")
        except Exception as e:
            print(f"Failed to add {col_name}: {e}")
            
    conn.commit()
    conn.close()

if __name__ == '__main__':
    migrate()
