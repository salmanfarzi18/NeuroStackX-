import os
import re
import glob

def parse_backend_apis():
    routes = set()
    base_dir = "C:/project/Multi-Agent AI-Powered Warehouse/backend/app"
    
    # We also need to find the prefix for each router.
    # But for a simple gap analysis, we can just look for the endpoint path inside @router.VERB("/path")
    # To do it accurately, let's parse main.py to see where routers are mounted.
    # Actually, we know they are usually mounted at /api/PREFIX/
    # A simplified static analysis:
    
    for filepath in glob.glob(f"{base_dir}/**/*.py", recursive=True):
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            
        # find @router.get("/path") or app.get("/path")
        matches = re.finditer(r'@(?:router|app)\.(get|post|put|delete)\(["\']([^"\']+)["\']', content)
        for match in matches:
            method = match.group(1).upper()
            path = match.group(2)
            
            # This is just the relative path. 
            # We can figure out the prefix by looking at APIRouter(prefix="/...")
            prefix_match = re.search(r'APIRouter\([^)]*prefix=["\']([^"\']+)["\']', content)
            prefix = prefix_match.group(1) if prefix_match else ""
            
            full_path = f"/api{prefix}{path}"
            # clean up double slashes
            full_path = full_path.replace("//", "/")
            if full_path.endswith('/') and len(full_path) > 1:
                full_path = full_path[:-1]
                
            routes.add((method, full_path))
            
    routes = sorted(list(routes))
    
    with open("backend_api_inventory.md", "w") as f:
        f.write("# Backend API Inventory\n\n")
        f.write("| Method | Endpoint | Response Model | Auth | Current Status |\n")
        f.write("|---|---|---|---|---|\n")
        for method, path in routes:
            f.write(f"| {method} | {path} | TBD | TBD | Exists |\n")
            
    print(f"Parsed {len(routes)} backend APIs statically")
    
    import json
    with open("backend_routes.json", "w") as f:
        json.dump(routes, f)

if __name__ == "__main__":
    parse_backend_apis()
