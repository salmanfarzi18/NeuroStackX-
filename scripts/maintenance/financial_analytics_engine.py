"""
Phase 18 – Standalone Financial Analytics Engine
Can be imported and run independently of the web server.
Usage: python financial_analytics_engine.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.core.database import SessionLocal
from app.agents.business_intelligence.financial_analytics_engine import FinancialAnalyticsEngine
from app.agents.business_intelligence.kpi_engine import KPIEngine
from datetime import datetime, timedelta
import json


def run_financial_analysis():
    """Run full financial analysis and print results."""
    db = SessionLocal()
    try:
        print("\n" + "="*70)
        print("  NeuroStackX Phase 18 – Financial Analytics Engine")
        print("="*70)

        engine = FinancialAnalyticsEngine(db)
        period_start = datetime.utcnow() - timedelta(days=30)
        period_end = datetime.utcnow()

        summary = engine.get_full_financial_summary(period_start, period_end)

        print(f"\n📅 Period: {period_start.strftime('%Y-%m-%d')} → {period_end.strftime('%Y-%m-%d')}")
        print(f"\n💰 REVENUE METRICS")
        print(f"   Revenue:             ${summary['revenue']:>12,.2f}")
        print(f"   Revenue Growth:      {summary['revenue_growth_pct']:>+11.2f}%")
        print(f"\n📊 PROFIT METRICS")
        print(f"   Gross Profit:        ${summary['gross_profit']:>12,.2f}")
        print(f"   Net Profit:          ${summary['net_profit']:>12,.2f}")
        print(f"   Gross Margin:        {summary['gross_margin_pct']:>11.2f}%")
        print(f"   Net Margin:          {summary['net_margin_pct']:>11.2f}%")
        print(f"\n💸 COST METRICS")
        print(f"   Total Expenses:      ${summary['total_expenses']:>12,.2f}")
        print(f"   Procurement Cost:    ${summary['procurement_cost']:>12,.2f}")
        print(f"   Transfer Cost:       ${summary['transfer_cost']:>12,.2f}")
        print(f"   Promotion Cost:      ${summary['promotion_cost']:>12,.2f}")
        print(f"   Holding Cost:        ${summary['holding_cost']:>12,.2f}")
        print(f"\n🏭 BALANCE SHEET")
        print(f"   Inventory Value:     ${summary['inventory_value']:>12,.2f}")
        print(f"   Cash Flow:           ${summary['cash_flow']:>12,.2f}")
        print(f"   Working Capital:     ${summary['working_capital']:>12,.2f}")
        print(f"\n🔮 FORECAST")
        print(f"   Forecasted Q Profit: ${summary['forecasted_profit_q']:>12,.2f}")

        print(f"\n📦 KPI METRICS")
        kpi_engine = KPIEngine(db)
        kpis = kpi_engine.get_all_kpis()
        for kpi in kpis:
            print(f"   {kpi['name']:<35} {kpi['value']:>8.2f} {kpi['unit']}")

        print(f"\n🏢 WAREHOUSE FINANCIALS")
        for wh in summary.get("warehouse_financials", []):
            print(f"   {wh['warehouse_name']:<20} Inv: ${wh['inventory_value']:>10,.2f}  Holding: ${wh['holding_cost']:>8,.2f}/mo")

        print("\n" + "="*70)
        print("✅ Financial Analysis Complete")
        print("="*70)

        return summary

    finally:
        db.close()


if __name__ == "__main__":
    result = run_financial_analysis()
