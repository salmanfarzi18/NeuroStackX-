import sqlite3

DB_PATH = "warehouse.db"
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='products';")
print("Products:")
print(c.fetchone()[0])

c.execute("SELECT id, name FROM products LIMIT 5;")
print("Sample products:", c.fetchall())

c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='product_batches';")
print("Product Batches:")
print(c.fetchone()[0])
conn.close()
