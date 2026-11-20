import sys
import os

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Login
login_data = {"username": "admin@warehouse.com", "password": "AdminPass123"}
resp = client.post("/api/auth/login-form", data=login_data)
print(f"Login Status Code: {resp.status_code}")
print(f"Login Response: {resp.json()}")
if resp.status_code != 200 or "access_token" not in resp.json():
    raise Exception(f"Login Failed: Did not receive access_token. Status: {resp.status_code} Response: {resp.json()}")
token = resp.json()["access_token"]
print('LOGIN: OK')

headers = {'Authorization': f'Bearer {token}'}

def call(method, path, body=None):
    try:
        if method == "GET":
            resp = client.get(path, headers=headers)
        elif method == "POST":
            resp = client.post(path, json=body, headers=headers)
        elif method == "PUT":
            resp = client.put(path, json=body, headers=headers)
        else:
            return "ERROR: Unsupported method", None
            
        result = resp.json()
        if resp.status_code >= 400:
            return f'HTTP {resp.status_code}: {resp.text[:200]}', None
            
        if isinstance(result, list):
            return f'OK [{len(result)} items]', result
        elif isinstance(result, dict):
            return f'OK {list(result.keys())[:5]}', result
        else:
            return f'OK', result
    except Exception as ex:
        return f'ERROR: {ex}', None


print()
print('=== RUN ORCHESTRATOR (ALL AGENTS) ===')
status, result = call('POST', '/api/agents/orchestrator/run-all')
print(f'run-all: {status}')

print()
print('=== EXECUTIVE AGENT RUN ===')
status, result = call('POST', '/api/agents/executive/run')
print(f'executive/run: {status}')

print()
print('=== APPROVE EXECUTIVE DECISIONS FOR PROCUREMENT ===')
_, decisions = call('GET', '/api/agents/executive/decisions')
if decisions:
    procure_decisions = [d for d in decisions if d.get('decision_type') == 'procure' and d.get('status') == 'Pending']
    print(f'  Found {len(procure_decisions)} pending procure decisions')
    for dec in procure_decisions[:3]:
        status, _ = call('PUT', f'/api/dashboard/decisions/{dec["id"]}', {'status': 'Approved'})
        print(f'  Approved decision {dec["id"]}: {status}')

print()
print('=== PROCUREMENT AGENT RUN ===')
status, result = call('POST', '/api/agents/procurement/run')
print(f'procurement/run: {status}')

status, plans = call('GET', '/api/agents/procurement/plans')
print(f'Get Plans: {status}')

print()
print('=== AI CHAT TEST ===')
status, chat_res = call('POST', '/api/ai/chat', {'message': 'Give me an executive warehouse summary'})
print(f'Chat: {status}')
if chat_res:
    txt = chat_res.get('text', '')[:150]
    conf = chat_res.get('confidence_score', 0)
    prov = chat_res.get('provider', '')
    print(f'  Text: {txt}')
    print(f'  Confidence: {conf} | Provider: {prov}')
    print(f'  Sources: {chat_res.get("sources", [])}')

print()
print('=== AI EXPLAIN DECISION ===')
_, decs = call('GET', '/api/agents/executive/decisions')
if decs and len(decs) > 0:
    dec_id = decs[0]['id']
    status, expl = call('GET', f'/api/ai/explain-decision/{dec_id}')
    print(f'explain-decision/{dec_id}: {status}')
    if expl:
        print(f'  Text: {expl.get("text", "")[:150]}')

print()
print('=== AI EXPLAIN PROCUREMENT ===')
_, pl = call('GET', '/api/agents/procurement/plans')
if pl and len(pl) > 0:
    plan_id = pl[0]['id']
    status, expl = call('GET', f'/api/ai/explain-procurement/{plan_id}')
    print(f'explain-procurement/{plan_id}: {status}')
    if expl:
        print(f'  Text: {expl.get("text", "")[:150]}')

print()
print('=== AI EXECUTIVE SUMMARY ===')
status, summary = call('GET', '/api/ai/executive-summary')
print(f'executive-summary: {status}')
if summary:
    print(f'  Summary: {summary}')

print()
print('=== REPORT GENERATION ===')
for fmt in ['CSV', 'EXCEL', 'PDF']:
    status, rep = call('POST', '/api/ai/generate-report', {'report_type': 'Inventory', 'file_format': fmt})
    print(f'generate-report ({fmt}): {status}')

print()
print('=== PLATFORM SETTINGS ===')
status, s = call('GET', '/api/ai/settings')
print(f'settings: {status} => {s}')

# Update setting
status, _ = call('POST', '/api/ai/settings', {'setting_key': 'ai_provider', 'setting_value': 'MOCK'})
print(f'update setting: {status}')

print()
print('=== ALL TESTS COMPLETED ===')
