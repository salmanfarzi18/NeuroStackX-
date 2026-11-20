import sqlite3
import os

db_path = os.path.join("backend", "warehouse.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

queries = [
    "ALTER TABLE promotion_recommendations ADD COLUMN batch_id INTEGER REFERENCES product_batches(id);",
    "ALTER TABLE promotion_campaigns ADD COLUMN batch_id INTEGER REFERENCES product_batches(id);"
]

for query in queries:
    try:
        cursor.execute(query)
        print(f"Executed: {query}")
    except sqlite3.OperationalError as e:
        print(f"Skipped (already exists or error): {e}")

conn.commit()
conn.close()
