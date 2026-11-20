import os
import urllib.request
import urllib.error
import json
import re

# Load frontend APIs
frontend_apis = []
with open("C:/project/Multi-Agent AI-Powered Warehouse/backend/frontend_api_inventory.md", "r", encoding="utf-8") as f:
    for line in f.readlines()[4:]:
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 3:
                path = parts[2]
                if path.startswith("/"):
                    path = path[1:]
                frontend_apis.append((parts[1], path))

# Need a valid token to bypass 401 Unauthorized
def get_token():
    url = "http://127.0.0.1:8000/api/auth/login"
    data = json.dumps({"username": "admin", "password": "AdminPass123"}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            res = json.loads(response.read().decode())
            return res.get("access_token")
    except Exception as e:
        print(f"Failed to get auth token: {e}")
        return None

token = get_token()
if not token:
    print("Cannot proceed without auth token.")
    exit(1)

results = {"200": [], "404": [], "500": [], "401": [], "other": []}

for method, path in frontend_apis:
    # Resolve dynamic params like ${id} with 1
    clean_path = re.sub(r'\$\{[^}]+\}', '1', path)
    url = f"http://127.0.0.1:8000/api/{clean_path}"
    
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    
    if method in ["POST", "PUT"]:
        req.add_header("Content-Type", "application/json")
        req.data = b"{}"
        
    try:
        with urllib.request.urlopen(req) as response:
            status = response.getcode()
            if status == 200:
                results["200"].append((method, url))
            else:
                results["other"].append((status, method, url))
    except urllib.error.HTTPError as e:
        status = e.code
        if status == 404:
            results["404"].append((method, url))
        elif status == 500:
            results["500"].append((method, url))
        elif status == 401:
            results["401"].append((method, url))
        else:
            results["other"].append((status, method, url))
    except urllib.error.URLError as e:
        results["other"].append(("Network Error", method, url))

# Generate Validation Report
with open("C:/project/Multi-Agent AI-Powered Warehouse/backend/backend_api_validation_report.md", "w", encoding="utf-8") as f:
    f.write("# Backend API Validation Report\n\n")
    f.write(f"- **Total APIs Tested**: {len(frontend_apis)}\n")
    f.write(f"- **Successful (200)**: {len(results['200'])}\n")
    f.write(f"- **Not Found (404)**: {len(results['404'])}\n")
    f.write(f"- **Internal Server Error (500)**: {len(results['500'])}\n")
    f.write(f"- **Unauthorized (401)**: {len(results['401'])}\n")
    f.write(f"- **Other Errors**: {len(results['other'])}\n\n")
    
    f.write("## ❌ 404 Not Found\n")
    for m, u in results["404"]: f.write(f"- {m} {u}\n")
    
    f.write("\n## 💥 500 Internal Server Error\n")
    for m, u in results["500"]: f.write(f"- {m} {u}\n")
    
    f.write("\n## ⚠️ Other Errors\n")
    for s, m, u in results["other"]: f.write(f"- [{s}] {m} {u}\n")

print(f"Validation complete! {len(results['404'])} endpoints are still 404.")
