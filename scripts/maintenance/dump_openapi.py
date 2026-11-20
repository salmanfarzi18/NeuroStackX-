import sys
import os
sys.path.insert(0, os.path.abspath('backend'))

from app.main import app

schema = app.openapi()
print("--- OPENAPI PATHS ---")
for p in schema.get("paths", {}).keys():
    print(p)
