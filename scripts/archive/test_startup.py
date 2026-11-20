import os
import sys

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

def test_startup():
    print("Testing Server Startup...")
    try:
        client = TestClient(app)
        response = client.get("/")
        if response.status_code == 200:
            print(f"[OK] Server root endpoint returned 200: {response.json()}")
            return True
        else:
            print(f"[FAIL] Server root endpoint returned {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print(f"[FAIL] Server startup failed: {e}")
        return False

if __name__ == "__main__":
    if test_startup():
        sys.exit(0)
    else:
        sys.exit(1)
