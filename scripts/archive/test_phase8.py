import requests
import datetime
import time
import json

BASE_URL = "http://127.0.0.1:8000"

def test_backend():
    print("Testing APIs...")
    report = {}

    # Login
    login_data = {
        "username": "admin@warehouse.com",
        "password": "AdminPass123"
    }
    resp = requests.post(f"{BASE_URL}/api/auth/login-form", data=login_data)
    if resp.status_code != 200:
        print("Login failed!")
        return
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Section 2: Barcode Lookup
    print("--- Section 2: Barcode Lookup ---")
    barcodes = {
        "Oreo": "1000000000001",
        "Rice": "1000000000002",
        "Chocolate": "1000000000003"
    }
    
    for name, b in barcodes.items():
        res = requests.post(f"{BASE_URL}/api/batch/lookup", json={"barcode": b}, headers=headers)
        print(f"Lookup {name}: {res.status_code}")
        if res.status_code == 200:
            print(res.json())

    # Section 3 & 4: Batch Registration & Inventory Sync
    print("\n--- Section 3 & 4: Batch Registration & Inventory Sync ---")
    # First get product id if exists
    oreo_barcode = barcodes["Oreo"]
    res = requests.get(f"{BASE_URL}/api/products/", headers=headers)
    oreo_prod = None
    if res.status_code == 200:
        for p in res.json():
            if p.get("name") == "Oreo" or p.get("sku") == oreo_barcode:
                oreo_prod = p
                break
    
    # Let's register a batch
    batch_num_a = f"OR2026A-{int(time.time())}"
    print(f"Registering Batch A: {batch_num_a}")
    res = requests.post(f"{BASE_URL}/api/batch/register", json={
        "product_id": oreo_prod.get("id", 1) if oreo_prod else 1,
        "supplier_id": 1,
        "barcode": oreo_barcode,
        "batch_number": batch_num_a,
        "quantity": 50,
        "manufacturing_date": datetime.datetime.now().strftime("%Y-%m-%d"),
        "expiry_date": (datetime.datetime.now() + datetime.timedelta(days=10)).strftime("%Y-%m-%d")
    }, headers=headers)
    print(f"Register Batch A response: {res.status_code}")
    if res.status_code == 200:
        print(res.json())
        batch_a_id = res.json()["id"]
        print(f"Batch A ID: {batch_a_id}")

    # Section 5: FEFO Validation
    print("\n--- Section 5: FEFO Validation ---")
    batch_num_b = f"OR2026B-{int(time.time())}"
    print(f"Registering Batch B: {batch_num_b}")
    res = requests.post(f"{BASE_URL}/api/batch/register", json={
        "product_id": oreo_prod.get("id", 1) if oreo_prod else 1,
        "supplier_id": 1,
        "barcode": oreo_barcode,
        "batch_number": batch_num_b,
        "quantity": 100,
        "manufacturing_date": datetime.datetime.now().strftime("%Y-%m-%d"),
        "expiry_date": (datetime.datetime.now() + datetime.timedelta(days=40)).strftime("%Y-%m-%d")
    }, headers=headers)
    print(f"Register Batch B response: {res.status_code}")
    if res.status_code == 200:
        print(res.json())
        batch_b_id = res.json()["id"]
    
    # Try creating a sale if possible
    try:
        if res.status_code == 200:
            # wait for db sync
            time.sleep(1)
            # Create a sale (dispatch)
            # What's the sale endpoint? Let's assume POST /api/sales/
            sale_res = requests.post(f"{BASE_URL}/api/sales/", json={
                "product_id": res.json()["product_id"],
                "quantity": 20,
                "sale_date": datetime.datetime.now().isoformat(),
                "customer_name": "Test Customer",
                "unit_price": 5.0,
                "total_price": 100.0,
                "status": "Completed"
            }, headers=headers)
            print(f"Sale Response: {sale_res.status_code}")
            print(sale_res.json())
    except Exception as e:
        print(e)
    
    # Check all batches for Oreo
    res = requests.get(f"{BASE_URL}/api/batch/all", headers=headers)
    if res.status_code == 200:
        batches = [b for b in res.json() if b["barcode"] == oreo_barcode]
        for b in batches:
            print(f"Batch {b['batch_number']}: Qty {b['quantity']}, Remaining {b['remaining_quantity']}, Expiry {b['expiry_date']}, Status {b['status']}")

    # Section 8: AI Assistant Validation
    print("\n--- Section 8: AI Assistant Validation ---")
    ai_q = {"message": "Show Oreo batches"}
    ai_res = requests.post(f"{BASE_URL}/api/ai/chat", json=ai_q, headers=headers)
    print(f"AI Response for '{ai_q['message']}': {ai_res.status_code}")
    if ai_res.status_code == 200:
        print(ai_res.json())

if __name__ == "__main__":
    test_backend()
