import sys
import os

sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import SessionLocal
from app.agents.promotion_agent.service import PromotionAgentService
import traceback

db = SessionLocal()
try:
    svc = PromotionAgentService(db)
    recs = svc.get_recommendations()
    print("Success:", recs)
except Exception as e:
    traceback.print_exc()
finally:
    db.close()
