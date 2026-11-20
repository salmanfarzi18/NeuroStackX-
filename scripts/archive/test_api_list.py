import os
import sys

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_all_apis():
    print("Testing All APIs...")
    client = TestClient(app)
    
    openapi_schema = app.openapi()
    paths = openapi_schema.get("paths", {})
    
    print(f"Found {len(paths)} unique paths.")
    
    endpoints = []
    for path, methods in paths.items():
        for method in methods.keys():
            endpoints.append((method.upper(), path))
            
    print(f"Total endpoints to test: {len(endpoints)}")
    
    # We will just print them out first to see what we are dealing with
    for method, path in endpoints:
        print(f"  {method} {path}")

if __name__ == "__main__":
    test_all_apis()
    sys.exit(0)
