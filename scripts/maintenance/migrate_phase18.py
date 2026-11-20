"""
Phase 18 – Database Migration Script
Creates all 12 new Phase 18 tables via SQLAlchemy metadata.
Run: python migrate_phase18.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.core.database import engine, Base, is_sqlite
from app.models import models
from sqlalchemy import inspect, text


PHASE18_TABLES = [
    "executive_reports",
    "business_kpis",
    "financial_metrics",
    "enterprise_scorecards",
    "executive_insights",
    "cost_analysis",
    "revenue_analysis",
    "benchmark_results",
    "board_meeting_reports",
    "sustainability_metrics",
    "financial_forecasts",
    "business_alerts",
]


def run_migration():
    print("\n" + "="*60)
    print("  NeuroStackX Phase 18 – Database Migration")
    print("="*60)

    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()

    print(f"\n📋 Existing tables: {len(existing_tables)}")

    # Create all tables (additive – safe to run multiple times)
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Base.metadata.create_all() completed")
    except Exception as e:
        print(f"❌ Error during create_all: {e}")
        return

    # Verify Phase 18 tables
    inspector2 = inspect(engine)
    new_tables = inspector2.get_table_names()
    print(f"\n📋 Total tables after migration: {len(new_tables)}")
    print("\n🏗️  Phase 18 Table Status:")
    for table in PHASE18_TABLES:
        if table in new_tables:
            print(f"   ✅ {table}")
        else:
            print(f"   ❌ {table} — MISSING")

    created = [t for t in PHASE18_TABLES if t in new_tables]
    missing = [t for t in PHASE18_TABLES if t not in new_tables]

    print(f"\n📊 Summary:")
    print(f"   Tables created/verified: {len(created)}/{len(PHASE18_TABLES)}")
    if missing:
        print(f"   Missing tables: {missing}")
    else:
        print("   All Phase 18 tables are ready ✅")

    print("\n" + "="*60)
    print("✅ Phase 18 Migration Complete")
    print("="*60)


if __name__ == "__main__":
    run_migration()
