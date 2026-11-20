
from app.core.database import SessionLocal
from app.agents.promotion_agent.promotion_selector import PromotionSelectorEngine
from app.agents.promotion_agent.promotion_score_engine import PromotionScoreEngine
from app.agents.promotion_agent.revenue_recovery_engine import RevenueRecoveryEngine
from app.agents.promotion_agent.waste_reduction_engine import WasteReductionEngine

def test_promotion_selection():
    # Scenario 1: Expiry = 10 Days -> FLASH_SALE
    sel1 = PromotionSelectorEngine.select_campaign(10, False)
    assert sel1["type"] == "FLASH_SALE", f"Expected FLASH_SALE, got {sel1['type']}"
    
    # Scenario 2: Expiry = 3 Days -> CLEARANCE
    sel2 = PromotionSelectorEngine.select_campaign(3, False)
    assert sel2["type"] == "CLEARANCE", f"Expected CLEARANCE, got {sel2['type']}"
    
    # Scenario 3: Slow Moving -> DISCOUNT
    sel3 = PromotionSelectorEngine.select_campaign(None, True)
    assert sel3["type"] == "DISCOUNT", f"Expected DISCOUNT, got {sel3['type']}"
    
    # Scenario 4: Both Slow Moving and Expiry = 10 days -> BUY_X_GET_Y
    sel4 = PromotionSelectorEngine.select_campaign(10, True)
    assert sel4["type"] == "BUY_X_GET_Y", f"Expected BUY_X_GET_Y, got {sel4['type']}"
    
def test_waste_reduction():
    assert WasteReductionEngine.calculate_reduction("CLEARANCE") == 90.0
    
def test_revenue_recovery():
    assert RevenueRecoveryEngine.calculate_recovery("CLEARANCE", 10.0, 100) == 500.0

if __name__ == "__main__":
    test_promotion_selection()
    test_waste_reduction()
    test_revenue_recovery()
    print("PHASE 10 CORE LOGIC VALIDATED ✅")
