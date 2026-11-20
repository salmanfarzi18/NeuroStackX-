import os
import sys

# Add the app directory to the system path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'app')))

from fastapi.testclient import TestClient
from main import app
from datetime import datetime, timedelta

client = TestClient(app)

def get_auth_headers():
    response = client.post("/api/auth/login", json={"username": "admin@warehouse.com", "password": "AdminPass123"})
    # wait, the previous code used /api/auth/login-form
    response = client.post("/api/auth/login-form", data={"username": "admin@warehouse.com", "password": "AdminPass123"})
    if response.status_code != 200:
        raise Exception(f"Login failed: {response.text}")
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_lookup_barcode():
    headers = get_auth_headers()
    response = client.post("/api/batch/lookup", json={"barcode": "1000000000001"}, headers=headers)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    assert response.json()["barcode"] == "1000000000001"
    print("test_lookup_barcode passed")

def test_register_valid_batch():
    headers = get_auth_headers()
    
    products_response = client.get("/api/products/", headers=headers)
    products = products_response.json()
    if not products:
        client.post("/api/products/", json={"name": "Oreo", "sku": "OREO-1", "category": "Snacks", "price": 10.0}, headers=headers)
        products = client.get("/api/products/", headers=headers).json()
    product_id = products[0]["id"]
    
    suppliers_response = client.get("/api/suppliers/", headers=headers)
    suppliers = suppliers_response.json()
    if not suppliers:
        client.post("/api/suppliers/", json={"name": "Nabisco", "contact_email": "nabisco@example.com"}, headers=headers)
        suppliers = client.get("/api/suppliers/", headers=headers).json()
    supplier_id = suppliers[0]["id"]

    batch_payload = {
        "product_id": product_id,
        "supplier_id": supplier_id,
        "barcode": "1000000000001",
        "batch_number": f"BATCH-TEST-{datetime.utcnow().timestamp()}",
        "quantity": 100,
        "manufacturing_date": datetime.utcnow().isoformat() + "Z",
        "expiry_date": (datetime.utcnow() + timedelta(days=365)).isoformat() + "Z"
    }
    
    response = client.post("/api/batch/register", json=batch_payload, headers=headers)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    assert batch_payload["batch_number"] in str(response.json())
    print("test_register_valid_batch passed")

    # test duplicate
    response = client.post("/api/batch/register", json=batch_payload, headers=headers)
    assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    print("test_register_duplicate_batch passed")

def test_register_invalid_product():
    headers = get_auth_headers()
    
    suppliers_response = client.get("/api/suppliers/", headers=headers)
    suppliers = suppliers_response.json()
    if not suppliers:
        client.post("/api/suppliers/", json={"name": "Nabisco", "contact_email": "nabisco@example.com"}, headers=headers)
        suppliers = client.get("/api/suppliers/", headers=headers).json()
    supplier_id = suppliers[0]["id"]

    batch_payload = {
        "product_id": 99999, # Invalid
        "supplier_id": supplier_id,
        "barcode": "1000000000001",
        "batch_number": "BATCH-TEST-2",
        "quantity": 100,
        "manufacturing_date": datetime.utcnow().isoformat() + "Z",
        "expiry_date": (datetime.utcnow() + timedelta(days=365)).isoformat() + "Z"
    }
    
    response = client.post("/api/batch/register", json=batch_payload, headers=headers)
    assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    print("test_register_invalid_product passed")

def test_get_stats():
    headers = get_auth_headers()
    resp = client.post("/api/ai/chat", json={"query": "summary"}, headers=headers)
    assert resp.status_code == 200
    assert "Batch" in resp.json()["text"]
    print("Scenario 5 [Executive AI Query]: OK (Output hidden for encoding safety)")
    print("=== ALL PHASE 8 TESTS PASSED ===")

if __name__ == "__main__":
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    try:
        test_lookup_barcode()
        test_register_valid_batch()
        test_register_invalid_product()
        test_get_stats()
        print("All Registration Scenarios Passed Successfully! 🚀")
    except Exception as e:
        print(f"Test failed: {e}")
        sys.exit(1)
