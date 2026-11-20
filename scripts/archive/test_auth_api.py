import urllib.request
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.models import User
import time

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
    
    print("Testing authenticated request to /api/dashboard/summary")
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        start = time.time()
        req = urllib.request.Request("http://127.0.0.1:8000/api/dashboard/summary", headers=headers)
        with urllib.request.urlopen(req) as response:
            status = response.status
            text = response.read().decode('utf-8')
            print(f"Status: {status}")
            print(f"Response (first 100 chars): {text[:100]}")
            print(f"Took: {time.time()-start:.2f}s")
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code} {e.read().decode('utf-8')} (took {time.time()-start:.2f}s)")
    except Exception as e:
        print("ERROR:", e)

if __name__ == "__main__":
    main()
