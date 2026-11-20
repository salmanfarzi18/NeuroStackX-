import json

with open("frontend_api_inventory.md", "r") as f:
    front_lines = f.readlines()

frontend_apis = []
for line in front_lines[4:]: # skip headers
    if "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3:
            frontend_apis.append((parts[1], parts[2]))

with open("backend_routes.json", "r") as f:
    backend_apis = json.load(f)

back_set = {f"{method} {path}" for method, path in backend_apis}
front_set = {f"{method} {path}" for method, path in frontend_apis}

existing = []
missing = []

for api in frontend_apis:
    sig = f"{api[0]} {api[1]}"
    
    # Simple matching (frontend paths might not have dynamic params perfectly mapped, but let's try direct matches first)
    found = False
    for b_method, b_path in backend_apis:
        if b_method == api[0]:
            # Regex match for path params e.g. /api/sales/{id} matching /api/sales/123
            import re
            b_regex = re.sub(r'\{[^}]+\}', r'[^/]+', b_path)
            if re.fullmatch(b_regex, api[1]):
                found = True
                break
    
    if found:
        existing.append(api)
    else:
        missing.append(api)

with open("api_gap_analysis.md", "w") as f:
    f.write("# API Gap Analysis\n\n")
    
    f.write("## ❌ Missing APIs (Required by Frontend but missing/broken in Backend)\n\n")
    f.write("| Method | Endpoint |\n")
    f.write("|---|---|\n")
    for method, path in sorted(missing):
        f.write(f"| {method} | {path} |\n")
        
    f.write("\n## ✓ Existing APIs (Implemented in Backend)\n\n")
    f.write("| Method | Endpoint |\n")
    f.write("|---|---|\n")
    for method, path in sorted(existing):
        f.write(f"| {method} | {path} |\n")
        
print(f"Gap analysis complete. {len(missing)} missing, {len(existing)} existing.")
