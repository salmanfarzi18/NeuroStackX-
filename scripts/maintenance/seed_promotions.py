import sys
import os
import random
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models import models

def seed_promotions():
    db = SessionLocal()
    try:
        if db.query(models.PromotionCampaign).first() is not None:
            print("Promotions already seeded.")
            return

        p_rice = db.query(models.Product).filter_by(sku="FOOD-RIC-10K").first()
        p_choc = db.query(models.Product).filter_by(sku="SNACK-CHOC-BOX").first()
        p_cola = db.query(models.Product).filter_by(sku="BEV-COLA-24").first()
        p_coffee = db.query(models.Product).filter_by(sku="BEV-COF-1K").first()

        today = datetime.utcnow()
        promo_campaigns = []
        for p in [p_rice, p_choc, p_cola, p_coffee]:
            if not p: continue
            for i in range(1, 4):
                c = models.PromotionCampaign(
                    product_id=p.id,
                    campaign_name=f"Historic Promo {i} for {p.name}",
                    campaign_type="discount",
                    discount_percentage=10.0 * i,
                    start_date=today - timedelta(days=30 * i),
                    end_date=today - timedelta(days=30 * i - 7),
                    status="COMPLETED",
                    priority_level="Medium"
                )
                promo_campaigns.append(c)
        
        db.add_all(promo_campaigns)
        db.commit()

        promo_performances = []
        saved_campaigns = db.query(models.PromotionCampaign).all()
        for c in saved_campaigns:
            rev_before = float(c.product.price) * random.randint(10, 50)
            rev_after = rev_before * (1.2 + random.random())
            perf = models.PromotionPerformance(
                campaign_id=c.id,
                product_id=c.product_id,
                sales_before=int(rev_before / float(c.product.price)),
                sales_after=int(rev_after / float(c.product.price)),
                inventory_before=100,
                inventory_after=100 - int(rev_after / float(c.product.price)),
                revenue_before=rev_before,
                revenue_after=rev_after,
                effectiveness_score=random.randint(40, 95)
            )
            promo_performances.append(perf)
            
        db.add_all(promo_performances)
        db.commit()
        print("Promotion history seeded successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    seed_promotions()
