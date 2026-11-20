import sys
import os
import json

# Add backend dir to python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app

def parse_backend_apis():
    routes = []
    for route in app.routes:
        if hasattr(route, "methods"):
            # skip websocket routes or non-standard
            for method in route.methods:
                if method not in ["GET", "POST", "PUT", "DELETE"]:
                    continue
                routes.append((method, route.path))
                
    # Sort them
    routes = sorted(list(set(routes)))
    
    with open("backend_api_inventory.md", "w") as f:
        f.write("# Backend API Inventory\n\n")
        f.write("| Method | Endpoint | Response Model | Auth | Current Status |\n")
        f.write("|---|---|---|---|---|\n")
        for method, path in routes:
            f.write(f"| {method} | {path} | TBD | TBD | Exists |\n")
            
    print(f"Parsed {len(routes)} backend APIs")
    
    # Save a JSON file for easy comparison
    with open("backend_routes.json", "w") as f:
        json.dump(routes, f)

if __name__ == "__main__":
    parse_backend_apis()
