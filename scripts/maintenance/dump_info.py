import os
import sqlite3

db_path = r'c:\project\Multi-Agent AI-Powered Warehouse\backend\warehouse.db'
conn = sqlite3.connect(db_path)
c = conn.cursor()

c.execute("SELECT id FROM products WHERE name='JimJam'")
product_id = c.fetchone()[0]

c.execute("SELECT id FROM vision_product_mappings WHERE yolo_label='jimjam'")
mapping_id = c.fetchone()[0]

c.execute("SELECT quantity_on_hand FROM inventory WHERE product_id=?", (product_id,))
stock = c.fetchone()[0]

c.execute("SELECT batch_number, expiry_date FROM product_batches WHERE product_id=?", (product_id,))
batch_info = c.fetchone()

print(f'Product ID: {product_id}')
print(f'Mapping ID: {mapping_id}')
print(f'Stock: {stock}')
print(f'Batch: {batch_info[0]}')
print(f'Expiry: {batch_info[1]}')
