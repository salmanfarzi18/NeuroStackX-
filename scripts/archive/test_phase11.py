import sys
import os
sys.path.insert(0, os.path.abspath('backend'))
os.chdir('backend')

from app.core.database import SessionLocal
from app.agents.fast_moving_agent.growth_engine import GrowthEngine
from app.agents.fast_moving_agent.velocity_engine import VelocityEngine
from app.agents.fast_moving_agent.stockout_engine import StockoutEngine
from app.agents.fast_moving_agent.safety_stock_engine import SafetyStockEngine
from app.agents.fast_moving_agent.revenue_protection_engine import RevenueProtectionEngine

def test_engines():
    print("--- Phase 11 Engine Validation ---")
    
    # 1. Growth Detection
    print("\n[1] Testing Growth Engine")
    scenarios = [
        {"prev": 100, "curr": 115, "expected": "WATCHLIST"}, # 15%
        {"prev": 100, "curr": 145, "expected": "FAST MOVING"}, # 45%
        {"prev": 100, "curr": 185, "expected": "HIGH GROWTH"}, # 85%
        {"prev": 100, "curr": 250, "expected": "EXPLOSIVE DEMAND"} # 150%
    ]
    for i, s in enumerate(scenarios, 1):
        g = GrowthEngine.calculate_growth_percentage(s["curr"], s["prev"])
        cls = GrowthEngine.classify_growth(g)
        passed = cls == s["expected"]
        print(f"Scenario {i}: Growth {g}% -> {cls} (Expected: {s['expected']}) [{'PASS' if passed else 'FAIL'}]")

    # 2. Velocity & Stockout
    print("\n[2] Testing Velocity & Stockout Prediction")
    # Stock = 50, Velocity = 25/day
    vel = VelocityEngine.calculate_velocity(175, 7) # 175 sold in 7 days = 25/day
    days = StockoutEngine.predict_days_until_stockout(50, vel)
    risk = StockoutEngine.classify_risk(days)
    passed_vel = vel == 25.0
    passed_days = days == 2
    passed_risk = risk == "EMERGENCY"
    print(f"Scenario 5: Velocity={vel}/day, Days to Stockout={days}, Risk={risk} [{'PASS' if passed_vel and passed_days and passed_risk else 'FAIL'}]")

    # 3. Revenue Protection
    print("\n[3] Testing Revenue Protection")
    rev = RevenueProtectionEngine.estimate_lost_revenue(200, 15.50) # Demand 200, Price 15.50
    passed_rev = rev == 3100.0
    print(f"Scenario 7: Estimated Lost Revenue = ${rev} [{'PASS' if passed_rev else 'FAIL'}]")

    # 4. Safety Stock
    print("\n[4] Testing Safety Stock Escalation")
    base_ss = 20
    new_ss_watchlist = SafetyStockEngine.calculate_new_safety_stock(base_ss, "WATCHLIST") # 20 * 1.2 = 24
    new_ss_explosive = SafetyStockEngine.calculate_new_safety_stock(base_ss, "EXPLOSIVE DEMAND") # 20 * 3.0 = 60
    passed_ss = new_ss_watchlist == 24 and new_ss_explosive == 60
    print(f"Watchlist Safety Stock: {new_ss_watchlist} (Expected 24) [{'PASS' if new_ss_watchlist == 24 else 'FAIL'}]")
    print(f"Explosive Safety Stock: {new_ss_explosive} (Expected 60) [{'PASS' if new_ss_explosive == 60 else 'FAIL'}]")

if __name__ == "__main__":
    test_engines()
