import requests

BASE_URL = "http://127.0.0.1:8000/api"

login_data = {"username": "admin", "password": "AdminPass123"}
resp = requests.post(f"{BASE_URL}/auth/login", json=login_data)
if resp.status_code == 200:
    token = resp.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
else:
    print("Failed to login", resp.text)
    exit(1)

print("Starting Orchestrator pipeline...")
r = requests.post(f"{BASE_URL}/agents/orchestrator/run-all", headers=headers)
print(f"Status: {r.status_code}")
try:
    print(r.json())
except Exception as e:
    print("Failed to parse JSON", r.text)
