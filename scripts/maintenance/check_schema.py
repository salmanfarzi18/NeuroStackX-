import sqlite3
import json

conn = sqlite3.connect('warehouse.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='vision_detections';")
vd_schema = cursor.fetchone()[0]

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='vision_audits';")
va_schema = cursor.fetchone()[0]

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='vision_analytics';")
van_schema = cursor.fetchone()[0]

cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='products';")
p_schema = cursor.fetchone()[0]

output = {
    'vision_detections_schema': vd_schema,
    'vision_audits_schema': va_schema,
    'vision_analytics_schema': van_schema,
    'products_schema': p_schema
}
print(json.dumps(output, indent=2))
