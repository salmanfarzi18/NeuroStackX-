import json
import re

with open('frontend_api_inventory.md', 'r', encoding='utf-8') as f:
    front_lines = f.readlines()

frontend_apis = []
for line in front_lines[4:]:
    if '|' in line:
        parts = [p.strip() for p in line.split('|')]
        if len(parts) >= 3:
            path = parts[1]
            if path.startswith('/'):
                path = path[1:] # strip leading slash
            frontend_apis.append((parts[0], path))

with open('backend_routes.json', 'r', encoding='utf-8') as f:
    backend_apis = json.load(f)

clean_backend_apis = []
for method, path in backend_apis:
    # clean /api/ or /api/api/ prefix
    path = re.sub(r'^(/api)+/', '', path)
    if path.startswith('/'):
        path = path[1:]
    clean_backend_apis.append((method, path))

existing = []
missing = []

for api in frontend_apis:
    f_method, f_path = api
    
    # Ignore query params in matching
    f_path_base = f_path.split('?')[0]
    # some frontend paths end with ${id} or similar dynamic var
    
    found = False
    for b_method, b_path in clean_backend_apis:
        if b_method == f_method:
            # regex to match dynamic paths
            # replace {id} with [^/]+
            b_regex = re.sub(r'\{[^}]+\}', r'[^/]+', b_path)
            
            # replace frontend ${id} with [^/]+
            f_regex = re.sub(r'\$\{[^}]+\}', r'[^/]+', f_path_base)
            
            # Try to match
            # If they both represent dynamic paths, they should match
            # Or just check string equality on the stripped version
            b_strip = re.sub(r'\{[^}]+\}', '', b_path).strip('/')
            f_strip = re.sub(r'\$\{[^}]+\}', '', f_path_base).strip('/')
            
            if b_strip == f_strip:
                found = True
                break
    
    if found:
        existing.append(api)
    else:
        missing.append(api)

with open('api_gap_analysis.md', 'w', encoding='utf-8') as f:
    f.write('# API Gap Analysis\n\n')
    f.write('## Missing APIs (Required by Frontend but missing in Backend)\n\n')
    f.write('| Method | Endpoint |\n')
    f.write('|---|---|\n')
    for method, path in sorted(missing):
        f.write(f'| {method} | /{path} |\n')
        
    f.write('\n## Existing APIs (Implemented in Backend)\n\n')
    f.write('| Method | Endpoint |\n')
    f.write('|---|---|\n')
    for method, path in sorted(existing):
        f.write(f'| {method} | /{path} |\n')
