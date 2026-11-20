import urllib.request
import concurrent.futures
import time
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.models import User

def fetch_url(url, token):
    try:
        start = time.time()
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req) as response:
            status = response.status
            return f"{url}: {status} (took {time.time()-start:.2f}s)"
    except urllib.error.HTTPError as e:
        return f"{url}: HTTPError {e.code} (took {time.time()-start:.2f}s)"
    except Exception as e:
        return f"{url}: ERROR {e} (took {time.time()-start:.2f}s)"

def main():
    db = SessionLocal()
    user = db.query(User).first()
    if not user:
        user = User(username="admin", email="admin@example.com", hashed_password="hashed", role="admin")
        db.add(user)
        db.commit()
        db.refresh(user)
        
    token = create_access_token({"sub": user.username})
    db.close()
    
    endpoints = [
        "http://127.0.0.1:8000/api/dashboard/summary",
        "http://127.0.0.1:8000/api/dashboard/widgets",
        "http://127.0.0.1:8000/api/sales/list",
        "http://127.0.0.1:8000/api/expenses/list",
        "http://127.0.0.1:8000/api/inventory/list",
        "http://127.0.0.1:8000/api/ai/recommendations",
        "http://127.0.0.1:8000/api/products/list",
        "http://127.0.0.1:8000/api/forecast/list",
        "http://127.0.0.1:8000/api/assistant/settings",
        "http://127.0.0.1:8000/api/assistant/insights"
    ]
    
    print("Testing 10 concurrent AUTHENTICATED requests to backend...")
    start_total = time.time()
    
    # Use sequential first to avoid immediate crash affecting others
    for url in endpoints:
        print(fetch_url(url, token))
        
    print(f"Total time: {time.time() - start_total:.2f}s")

if __name__ == "__main__":
    main()
