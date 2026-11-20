import time
import sys
from app.core.database import SessionLocal
from app.agents.business_intelligence.service import BusinessIntelligenceService
from datetime import datetime, timedelta

def main():
    print("Testing BI service speed...")
    db = SessionLocal()
    svc = BusinessIntelligenceService(db)
    period_start = datetime.utcnow() - timedelta(days=30)
    
    t0 = time.time()
    financial = svc.financial.get_full_financial_summary(period_start)
    print(f"1. Financial Summary took: {time.time() - t0:.2f}s")
    
    t0 = time.time()
    kpis = svc.kpi.get_all_kpis()
    print(f"2. KPIs took: {time.time() - t0:.2f}s")
    
    t0 = time.time()
    alert_summary = svc.alerts.get_alert_summary()
    print(f"3. Alerts took: {time.time() - t0:.2f}s")
    
    t0 = time.time()
    enterprise_score = svc.kpi.enterprise_readiness_score()
    print(f"4. Enterprise Score took: {time.time() - t0:.2f}s")
    
    t0 = time.time()
    sustainability = svc.sustainability.get_full_sustainability_report()
    print(f"5. Sustainability took: {time.time() - t0:.2f}s")
    
    db.close()

if __name__ == "__main__":
    main()
