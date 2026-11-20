import requests

BASE_URL = "http://127.0.0.1:8000/api"

login_data = {"username": "admin", "password": "AdminPass123"}
resp = requests.post(f"{BASE_URL}/auth/login", json=login_data)
if resp.status_code == 200:
    token = resp.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
else:
    print("Failed to login")
    exit(1)

print("Running slow moving agent...")
r_run = requests.post(f"{BASE_URL}/agents/slow-moving/run", headers=headers)
print(f"Run status: {r_run.status_code}")

print("Fetching slow moving promotions...")
r = requests.get(f"{BASE_URL}/agents/slow-moving/promotions", headers=headers)
print(f"Status: {r.status_code}")
try:
    print(r.json())
except Exception as e:
    print("Failed to parse JSON")
