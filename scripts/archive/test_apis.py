import requests

BASE_URL = "http://127.0.0.1:8000/api/fast-moving-agent"

# Assuming we might need a token, but let's try without if auth isn't strictly enforced for GETs.
# The user's prompt says "Verify endpoint returns 200".
# Let's try to get a token first.
login_data = {
    "username": "admin",
    "password": "admin_password"
}
resp = requests.post("http://127.0.0.1:8000/api/auth/login-form", data=login_data)
if resp.status_code == 200:
    token = resp.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
else:
    print("Failed to login, using empty headers")
    headers = {}

endpoints = [
    "/assessments",
    "/high-growth",
    "/explosive-demand",
    "/stockout-risk",
    "/statistics"
]

print("--- STEP 2: API VALIDATION ---")
for ep in endpoints:
    url = BASE_URL + ep
    r = requests.get(url, headers=headers)
    print(f"GET {ep} - Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        if isinstance(data, list):
            print(f"  Returned {len(data)} items.")
        elif isinstance(data, dict):
            print(f"  Returned dict with keys: {list(data.keys())}")
        else:
            print(f"  Returned: {data}")
    else:
        print(f"  Error: {r.text}")
