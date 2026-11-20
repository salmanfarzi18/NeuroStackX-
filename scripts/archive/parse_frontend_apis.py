import os
import re
import json

FRONTEND_API_TS = "C:/project/Multi-Agent AI-Powered Warehouse/frontend/src/lib/api.ts"

def parse_frontend_apis():
    with open(FRONTEND_API_TS, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Simple regex to find fetchAPI('/path'...)
    # Looks for: fetchAPI(`/path...` or fetchAPI('/path...
    matches = re.finditer(r"fetchAPI\((['\"`])([^'\"`\?]+)(.*?\))", content)
    
    apis = set()
    for match in matches:
        path = match.group(2)
        # Check method if exists
        method = "GET"
        if "method: 'POST'" in match.group(3) or 'method: "POST"' in match.group(3):
            method = "POST"
        elif "method: 'PUT'" in match.group(3) or 'method: "PUT"' in match.group(3):
            method = "PUT"
        elif "method: 'DELETE'" in match.group(3) or 'method: "DELETE"' in match.group(3):
            method = "DELETE"
        
        # Clean path, remove trailing slashes unless it's just root
        if path.endswith('/') and len(path) > 1:
            path = path[:-1]
        
        apis.add((method, path))
    
    return sorted(list(apis))

if __name__ == "__main__":
    frontend_apis = parse_frontend_apis()
    
    # Generate frontend_api_inventory.md
    with open("frontend_api_inventory.md", "w") as f:
        f.write("# Frontend API Inventory\n\n")
        f.write("| Method | Endpoint | Purpose | Backend Status |\n")
        f.write("|---|---|---|---|\n")
        for method, path in frontend_apis:
            f.write(f"| {method} | {path} | TBD | TBD |\n")
            
    print(f"Parsed {len(frontend_apis)} frontend APIs")
