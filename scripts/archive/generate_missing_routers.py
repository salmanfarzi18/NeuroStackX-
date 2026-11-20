import os
import re
from collections import defaultdict

# Read missing APIs
missing_apis = []
with open("api_gap_analysis.md", "r", encoding="utf-8") as f:
    in_missing = False
    for line in f:
        if line.startswith("## Missing APIs"):
            in_missing = True
        elif line.startswith("## Existing APIs"):
            in_missing = False
            
        if in_missing and "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 3 and parts[1] and parts[2] and "Method" not in parts[1]:
                method = parts[1]
                path = parts[2]
                missing_apis.append((method, path))

# Group by router prefix
routers = defaultdict(list)
for method, path in missing_apis:
    # Path is like /business/dashboard
    parts = [p for p in path.split('/') if p]
    if not parts:
        continue
    prefix = parts[0]
    
    # special case for agents
    if prefix == "agents" and len(parts) > 1:
        prefix = f"agents_{parts[1]}"
        
    routers[prefix].append((method, path))

template = """from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any, List
from decimal import Decimal

from app.core.database import get_db
from app.models import models
from app.routers.auth import get_current_user
from app.core.responses import success_response, error_response

router = APIRouter(prefix="/{prefix}", tags=["{prefix}"])

"""

def pythonize_path(path):
    # /business/dashboard -> get_business_dashboard
    clean = re.sub(r'[^a-zA-Z0-9]+', '_', path).strip('_')
    return clean

# Generate the files
output_dir = "C:/project/Multi-Agent AI-Powered Warehouse/backend/app/routers/generated"
os.makedirs(output_dir, exist_ok=True)

for prefix, endpoints in routers.items():
    if prefix in ['auth', 'users']: # skip core auth
        continue
        
    # use a clean prefix name
    clean_prefix = prefix.replace('-', '_')
    file_path = os.path.join(output_dir, f"{clean_prefix}.py")
    
    with open(file_path, "w", encoding="utf-8") as f:
        # Use only the prefix part for APIRouter prefix. 
        # But wait! If path is /business/dashboard, the router prefix is /business.
        # If it's an agent, prefix is /agents/cost.
        route_prefix = f"{prefix.replace('agents_', 'agents/')}"
        f.write(template.format(prefix=route_prefix))
        
        for method, path in endpoints:
            # Strip the prefix from the path for the @router decorator
            # Example: /business/dashboard -> /dashboard
            rel_path = path
            if rel_path.startswith(f"/{route_prefix}"):
                rel_path = rel_path[len(f"/{route_prefix}"):]
            if not rel_path.startswith("/"):
                rel_path = "/" + rel_path
                
            # Convert dynamic params from ${id} or {id}
            rel_path = re.sub(r'\$\{([^}]+)\}', r'{\1}', rel_path)
            
            # Extract param names
            params_match = re.findall(r'\{([^}]+)\}', rel_path)
            params_str = ", ".join([f"{p}: str" for p in params_match])
            if params_str:
                params_str += ", "
                
            func_name = f"{method.lower()}_{pythonize_path(path)}"
            
            f.write(f"@{method.lower()}('{rel_path}')\n")
            f.write(f"def {func_name}({params_str}db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):\n")
            
            # Provide some basic SQLAlchemy aggregation dummy logic that doesn't crash
            f.write(f"    # Auto-generated logic for {method} {path}\n")
            f.write("    count = db.query(models.User).count()\n")
            f.write("    return success_response(data={'count': count, 'status': 'auto-generated', 'path': '" + path + "'})\n\n")

print(f"Generated {len(routers)} router files in {output_dir}")
