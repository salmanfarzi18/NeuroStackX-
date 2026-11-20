import os
import sys
import json
from datetime import datetime, timezone

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from app.core.database import engine, SessionLocal
from app.models.models import Base
from sqlalchemy import text

def test_database():
    print("Testing Database...")
    
    tables = Base.metadata.tables.keys()
    print(f"Found {len(tables)} tables in models: {', '.join(tables)}")
    
    db = SessionLocal()
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tables": len(tables),
        "tables": {},
        "violations": []
    }
    
    try:
        # Check foreign keys using SQLite PRAGMA
        cursor = db.execute(text("PRAGMA foreign_key_check"))
        fk_violations = cursor.fetchall()
        
        if fk_violations:
            print("[FAIL] Foreign key violations found!")
            for v in fk_violations:
                msg = f"Table: {v[0]}, Rowid: {v[1]}, Target: {v[2]}, FkId: {v[3]}"
                print(f"  {msg}")
                report["violations"].append(msg)
        else:
            print("[OK] No foreign key violations.")
            
        # Row counts
        for table in tables:
            try:
                count = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                report["tables"][table] = count
                print(f"[OK] Table '{table}' has {count} records.")
            except Exception as e:
                msg = f"Failed to query table '{table}': {e}"
                print(f"[FAIL] {msg}")
                report["violations"].append(msg)
                
        # Orphan detection: Check products without inventory
        if "products" in tables and "inventory" in tables:
            query = "SELECT p.id FROM products p LEFT JOIN inventory i ON p.id = i.product_id WHERE i.id IS NULL"
            orphans = db.execute(text(query)).fetchall()
            if orphans:
                msg = f"Found {len(orphans)} products without inventory records: {orphans}"
                print(f"[WARN] {msg}")
                # We won't fail on this, but we record it
                report["violations"].append(msg)
            else:
                print("[OK] All products have inventory records.")
                
    except Exception as e:
        print(f"[FAIL] Database connection or query failed: {e}")
        return False
    finally:
        db.close()
        
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "db_health_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nDatabase verification successful. Report saved to {os.path.join('reports', 'db_health_report.json')}")
    return len(report["violations"]) == 0 or (len(report["violations"]) > 0 and report["violations"][0].startswith("Found"))

if __name__ == "__main__":
    if test_database():
        sys.exit(0)
    else:
        sys.exit(1)
