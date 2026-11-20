import os
import sys
import subprocess
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
python_exec = os.path.join(base_dir, ".venv", "Scripts", "python.exe")

if not os.path.exists(python_exec):
    print(f"Error: Virtual environment python not found at {python_exec}")
    sys.exit(1)

reports_dir = os.path.join(base_dir, "reports")
os.makedirs(reports_dir, exist_ok=True)

test_suite = [
    {"name": "Database Health", "script": "test_db.py", "type": "backend"},
    {"name": "Database Integrity", "script": "test_db_integrity.py", "type": "backend"},
    {"name": "Module Imports", "script": "test_imports.py", "type": "backend"},
    {"name": "API GET Endpoints", "script": "test_api_get.py", "type": "backend"},
    {"name": "API POST/PUT/DELETE", "script": "test_api_post.py", "type": "backend"},
    {"name": "Security Audits", "script": "test_security.py", "type": "backend"},
    {"name": "Multi-Agent Workflows", "script": "test_agents.py", "type": "backend"},
    {"name": "Executive Decisions", "script": "test_exec.py", "type": "backend"},
    {"name": "Procurement Agent", "script": "test_procurement.py", "type": "backend"},
    {"name": "Generative AI Validation", "script": "test_ai.py", "type": "backend"},
    {"name": "AI 50-Questions", "script": "test_ai_50q.py", "type": "backend"},
    {"name": "Reporting Engine", "script": "test_reports.py", "type": "backend"},
    {"name": "Performance Benchmark", "script": "test_performance.py", "type": "backend"},
]

results = {
    "timestamp": datetime.utcnow().isoformat(),
    "tests": [],
    "summary": {
        "total": len(test_suite),
        "passed": 0,
        "failed": 0,
        "success_rate": 0.0
    }
}

print("="*60)
print("  NEUROSTACKX PHASE 7 SYSTEM VALIDATION MASTER RUNNER  ")
print("="*60)

for test in test_suite:
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Running {test['name']} ({test['script']})...")
    
    script_path = os.path.join(base_dir, test["script"])
    if not os.path.exists(script_path):
        print(f"  -> File not found! SKIP.")
        results["tests"].append({"name": test['name'], "status": "FAIL (Not Found)"})
        results["summary"]["failed"] += 1
        continue
        
    try:
        # Run process
        process = subprocess.run([python_exec, script_path], cwd=base_dir, capture_output=True, text=True)
        
        status = "PASS" if process.returncode == 0 else "FAIL"
        
        if process.returncode == 0:
            results["summary"]["passed"] += 1
            print(f"  -> [PASS]")
        else:
            results["summary"]["failed"] += 1
            print(f"  -> [FAIL] (Exit Code {process.returncode})")
            print("  --- ERROR LOG ---")
            for line in process.stdout.splitlines()[-10:]:
                print(f"    {line}")
            for line in process.stderr.splitlines()[-10:]:
                print(f"    {line}")
                
        results["tests"].append({
            "name": test["name"],
            "script": test["script"],
            "status": status,
            "stdout": process.stdout[:1000] if process.returncode != 0 else "" # Keep some output on fail
        })
        
    except Exception as e:
        print(f"  -> [ERROR] Failed to run {test['script']}: {e}")
        results["summary"]["failed"] += 1
        results["tests"].append({"name": test["name"], "status": f"ERROR: {str(e)}"})

# Calculate success rate
if results["summary"]["total"] > 0:
    results["summary"]["success_rate"] = round((results["summary"]["passed"] / results["summary"]["total"]) * 100, 2)

# Save master report
report_path = os.path.join(reports_dir, "phase7_master_results.json")
with open(report_path, "w") as f:
    json.dump(results, f, indent=4)

print("="*60)
print(f"  VALIDATION COMPLETE: {results['summary']['passed']}/{results['summary']['total']} PASSED ({results['summary']['success_rate']}%)")
print(f"  Results saved to: {report_path}")
print("="*60)
