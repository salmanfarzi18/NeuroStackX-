import os
import requests
import time
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

def get_auth_headers():
    response = requests.post(f"{BASE_URL}/api/auth/login-form", data={"username": "admin@warehouse.com", "password": "AdminPass123"})
    if response.status_code != 200:
        raise Exception(f"Login failed: {response.text}")
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

headers = get_auth_headers()
print("Auth successful!")

# STEP 3: Create real test data
print("\n=== STEP 3: Create real test data ===")
# Ensure product exists
product_res = requests.post(f"{BASE_URL}/api/products/", json={"name": "Oreo", "sku": "OREO-P8", "category": "Snacks", "price": 5.0}, headers=headers)
if product_res.status_code not in (200, 201):
    products = requests.get(f"{BASE_URL}/api/products/", headers=headers).json()
    product_id = next((p["id"] for p in products if p["sku"] == "OREO-P8"), None)
    if not product_id: product_id = products[0]["id"]
else:
    product_id = product_res.json()["id"]

# Ensure supplier exists
supplier_res = requests.post(f"{BASE_URL}/api/suppliers/", json={"name": "Test Supplier", "contact_email": "test@supplier.com"}, headers=headers)
if supplier_res.status_code not in (200, 201):
    suppliers = requests.get(f"{BASE_URL}/api/suppliers/", headers=headers).json()
    supplier_id = next((s["id"] for s in suppliers if s["name"] == "Test Supplier"), None)
    if not supplier_id: supplier_id = suppliers[0]["id"]
else:
    supplier_id = supplier_res.json()["id"]

# Get initial inventory
inv_res = requests.get(f"{BASE_URL}/api/inventory/{product_id}", headers=headers)
initial_inv_qty = inv_res.json().get("quantity_on_hand", 0) if inv_res.status_code == 200 else 0

batch_payload = {
    "product_id": product_id,
    "supplier_id": supplier_id,
    "barcode": f"OR2026A-{int(time.time())}",
    "batch_number": f"OR2026A-{int(time.time())}",
    "quantity": 50,
    "manufacturing_date": datetime.utcnow().isoformat() + "Z",
    "expiry_date": (datetime.utcnow() + timedelta(days=100)).isoformat() + "Z"
}

reg_res = requests.post(f"{BASE_URL}/api/batch/register", json=batch_payload, headers=headers)
print("Batch Creation Response:", reg_res.status_code)
batch_data = reg_res.json()
print("Batch Data:", batch_data)

# Check inventory
inv_res2 = requests.get(f"{BASE_URL}/api/inventory/", headers=headers)
final_inv = next((i for i in inv_res2.json() if i["product_id"] == product_id), None)
print("Updated Inventory for Product:", final_inv)

# STEP 4: FEFO validation
print("\n=== STEP 4: FEFO validation ===")
# Create Batch A (Earlier Expiry)
batch_a_payload = {
    "product_id": product_id,
    "supplier_id": supplier_id,
    "barcode": "FEFO-A",
    "batch_number": f"FEFO-A-{int(time.time())}",
    "quantity": 50,
    "manufacturing_date": datetime.utcnow().isoformat() + "Z",
    "expiry_date": (datetime.utcnow() + timedelta(days=10)).isoformat() + "Z"
}
batch_a = requests.post(f"{BASE_URL}/api/batch/register", json=batch_a_payload, headers=headers).json()

# Create Batch B (Later Expiry)
batch_b_payload = {
    "product_id": product_id,
    "supplier_id": supplier_id,
    "barcode": "FEFO-B",
    "batch_number": f"FEFO-B-{int(time.time())}",
    "quantity": 100,
    "manufacturing_date": datetime.utcnow().isoformat() + "Z",
    "expiry_date": (datetime.utcnow() + timedelta(days=20)).isoformat() + "Z"
}
batch_b = requests.post(f"{BASE_URL}/api/batch/register", json=batch_b_payload, headers=headers).json()

print(f"Before Sale -> Batch A: {batch_a['remaining_quantity']}, Batch B: {batch_b['remaining_quantity']}")

# Create sale
sale_payload = {"product_id": product_id, "quantity": 60}
sale_res = requests.post(f"{BASE_URL}/api/sales/", json=sale_payload, headers=headers)
print("Sale Response:", sale_res.status_code)

batch_a_after = requests.get(f"{BASE_URL}/api/batch/{batch_a['id']}", headers=headers).json()
batch_b_after = requests.get(f"{BASE_URL}/api/batch/{batch_b['id']}", headers=headers).json()
print(f"After Sale -> Batch A: {batch_a_after['remaining_quantity']}, Batch B: {batch_b_after['remaining_quantity']}")

# STEP 5: Batch Status validation
print("\n=== STEP 5: Batch Status validation ===")
# Create ACTIVE, EXPIRING_SOON, CRITICAL, EXPIRED batches
active_payload = batch_a_payload.copy()
active_payload["batch_number"] = f"ACTIVE-{int(time.time())}"
active_payload["expiry_date"] = (datetime.utcnow() + timedelta(days=100)).isoformat() + "Z"
active_b = requests.post(f"{BASE_URL}/api/batch/register", json=active_payload, headers=headers).json()

expiring_payload = batch_a_payload.copy()
expiring_payload["batch_number"] = f"EXPIRING-{int(time.time())}"
expiring_payload["expiry_date"] = (datetime.utcnow() + timedelta(days=20)).isoformat() + "Z"
expiring_b = requests.post(f"{BASE_URL}/api/batch/register", json=expiring_payload, headers=headers).json()

critical_payload = batch_a_payload.copy()
critical_payload["batch_number"] = f"CRITICAL-{int(time.time())}"
critical_payload["expiry_date"] = (datetime.utcnow() + timedelta(days=2)).isoformat() + "Z"
critical_b = requests.post(f"{BASE_URL}/api/batch/register", json=critical_payload, headers=headers).json()

expired_payload = batch_a_payload.copy()
expired_payload["batch_number"] = f"EXPIRED-{int(time.time())}"
expired_payload["manufacturing_date"] = (datetime.utcnow() - timedelta(days=10)).isoformat() + "Z"
expired_payload["expiry_date"] = (datetime.utcnow() - timedelta(days=5)).isoformat() + "Z"
expired_b = requests.post(f"{BASE_URL}/api/batch/register", json=expired_payload, headers=headers).json()

def get_batch_status(b_json, name):
    if "id" in b_json:
        print(f"{name} batch:", requests.get(f"{BASE_URL}/api/batch/{b_json['id']}", headers=headers).json().get("status"))
    else:
        print(f"{name} batch creation failed:", b_json)

print("Status of batches:")
get_batch_status(active_b, "Active")
get_batch_status(expiring_b, "Expiring")
get_batch_status(critical_b, "Critical")
get_batch_status(expired_b, "Expired")

# STEP 6: Validate APIs
print("\n=== STEP 6: Validate APIs ===")
print("POST /api/batch/lookup:", requests.post(f"{BASE_URL}/api/batch/lookup", json={"barcode": "OR2026A"}, headers=headers).status_code)
print("POST /api/batch/register: [tested above]")
print("GET /api/batch/all:", requests.get(f"{BASE_URL}/api/batch/all", headers=headers).status_code)
print("GET /api/batch/{id}:", requests.get(f"{BASE_URL}/api/batch/{batch_data['id']}", headers=headers).status_code)
print("GET /api/batch/product/{id}:", requests.get(f"{BASE_URL}/api/batch/product/{product_id}", headers=headers).status_code)
print("PUT /api/batch/{id}:", requests.put(f"{BASE_URL}/api/batch/{batch_data['id']}?quantity=200", headers=headers).status_code)
print("DELETE /api/batch/{id}:", requests.delete(f"{BASE_URL}/api/batch/{batch_a['id']}", headers=headers).status_code)

# STEP 7: Validate Executive AI
print("\n=== STEP 7: Validate Executive AI ===")
queries = [
    "Show Oreo batches",
    "Which products expire next month?",
    "Show oldest inventory",
    "Which supplier delivered Oreo?"
]
for q in queries:
    resp = requests.post(f"{BASE_URL}/api/ai/chat", json={"query": q}, headers=headers)
    print(f"Query: {q}")
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.json().get('text', '')[:100]}...\n")
