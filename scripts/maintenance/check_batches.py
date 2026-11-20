import sys, os, requests
BASE_URL='http://localhost:8000'
r = requests.post(f'{BASE_URL}/api/auth/login-form', data={'username': 'admin@warehouse.com', 'password': 'AdminPass123'})
headers = {'Authorization': f'Bearer {r.json()["access_token"]}'}
b = requests.get(f'{BASE_URL}/api/batch/all', headers=headers).json()
for batch in b:
    print(f"Batch {batch['batch_number']}: qty {batch['quantity']}, rem {batch['remaining_quantity']}")
