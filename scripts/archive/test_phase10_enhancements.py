import sys
import os
import json
sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import SessionLocal
from app.models.models import Product, PromotionCampaign, PromotionPerformance
from app.agents.promotion_agent.service import PromotionAgentService
from app.agents.promotion_agent.roi_engine import PromotionROIEngine
from app.agents.promotion_agent.campaign_learning_engine import CampaignLearningEngine
from datetime import datetime, timedelta

def run_tests():
    db = SessionLocal()
    
    print("--- Phase 10 Enhancements Validation ---")
    
    # 1. Test Service Defaults
    print("\n1. Testing Campaign Defaults (auto_generated, PENDING)")
    svc = PromotionAgentService(db)
    
    # Clean up existing dummy product
    existing_prod = db.query(Product).filter(Product.sku == "TEST-ENH-101").first()
    if existing_prod:
        db.query(PromotionPerformance).filter(PromotionPerformance.campaign_id.in_(
            db.query(PromotionCampaign.id).filter(PromotionCampaign.product_id == existing_prod.id)
        )).delete(synchronize_session=False)
        db.query(PromotionCampaign).filter(PromotionCampaign.product_id == existing_prod.id).delete(synchronize_session=False)
        db.query(Product).filter(Product.id == existing_prod.id).delete(synchronize_session=False)
        db.commit()

    # Create a dummy product
    prod = Product(
        name="Test Enhancements Product",
        sku="TEST-ENH-101",
        category="Dairy",
        price=10.0,
        supplier_id=1
    )
    db.add(prod)
    db.commit()
    db.refresh(prod)
    
    # Manually call create campaign
    svc._create_campaign(
        product=prod,
        batch_id=None,
        current_stock=100,
        expiry_days=5,
        is_slow_moving=False,
        risk_source="EXPIRY"
    )
    
    camp = db.query(PromotionCampaign).filter(PromotionCampaign.product_id == prod.id).first()
    print(f"Created Campaign: {camp.campaign_name}")
    print(f"Auto Generated: {camp.auto_generated}")
    print(f"Approval Status: {camp.approval_status}")
    print(f"Status: {camp.status}")
    
    # 2. Test ROI Engine and Effectiveness
    print("\n2. Testing ROI and Effectiveness Engines")
    
    perf = PromotionPerformance(
        campaign_id=camp.id,
        product_id=prod.id,
        sales_before=10,
        sales_after=40, # Sales lift of 30
        inventory_before=100,
        inventory_after=60,
        revenue_before=100.0,
        revenue_after=320.0, # Revenue gain of 220
        waste_before=50.0,
        waste_after=10.0 # Waste reduction of 40
    )
    db.add(perf)
    db.commit()
    db.refresh(perf)
    
    effectiveness = PromotionROIEngine.calculate_effectiveness(perf)
    roi = PromotionROIEngine.calculate_roi(revenue_gain=220.0, promotion_cost=80.0) # Assume 80$ cost of discount
    
    camp.campaign_effectiveness = effectiveness
    db.commit()
    
    print(f"Effectiveness Score: {effectiveness}")
    print(f"ROI Percentage: {roi}%")
    
    # 3. Test Learning Engine
    print("\n3. Testing Campaign Learning Engine")
    
    # Create another campaign
    camp2 = PromotionCampaign(
        product_id=prod.id,
        campaign_name="Test BOGO",
        campaign_type="BOGO",
        start_date=datetime.utcnow(),
        end_date=datetime.utcnow() + timedelta(days=7),
        priority_level="HIGH",
        campaign_effectiveness=88.0 # Setting hardcoded effectiveness
    )
    db.add(camp2)
    db.commit()
    
    learning_engine = CampaignLearningEngine(db)
    insights = learning_engine.analyze_historical_performance()
    
    print("Strategy Insights:")
    print(json.dumps(insights, indent=2))
    
    db.close()

if __name__ == "__main__":
    run_tests()
