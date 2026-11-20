import os
import sys
import json
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from app.core.database import SessionLocal, engine
from app.models.models import Base
from sqlalchemy import text

def test_db_integrity():
    print("Running Database Integrity Checks...")
    db = SessionLocal()
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "violations": []
    }
    
    try:
        # 1. SQLite PRAGMA integrity_check
        cursor = db.execute(text("PRAGMA integrity_check"))
        result = cursor.fetchall()
        if result and result[0][0] == "ok":
            print("[OK] PRAGMA integrity_check passed.")
        else:
            msg = f"PRAGMA integrity_check failed: {result}"
            print(f"[FAIL] {msg}")
            report["violations"].append(msg)
            
        # 2. Null handling check
        print("Checking for illegal NULLs in all tables...")
        for table in Base.metadata.tables.values():
            table_name = table.name
            for col in table.columns:
                if not col.nullable and not col.primary_key:
                    # SQLite workaround: Sometimes booleans or auto dates can be weird, but let's check
                    query = f"SELECT count(*) FROM {table_name} WHERE {col.name} IS NULL"
                    count = db.execute(text(query)).scalar()
                    if count > 0:
                        msg = f"Found {count} NULL values in {table_name}.{col.name} despite not nullable constraint."
                        print(f"[FAIL] {msg}")
                        report["violations"].append(msg)
        print("[OK] Illegal NULLs check completed.")
        
        # 3. Duplicate checks for unique constraints
        print("Checking unique constraints for duplicates...")
        for table in Base.metadata.tables.values():
            table_name = table.name
            for col in table.columns:
                if col.unique:
                    query = f"SELECT {col.name}, COUNT(*) FROM {table_name} WHERE {col.name} IS NOT NULL GROUP BY {col.name} HAVING COUNT(*) > 1"
                    dups = db.execute(text(query)).fetchall()
                    if dups:
                        msg = f"Duplicates found in {table_name}.{col.name}: {dups}"
                        print(f"[FAIL] {msg}")
                        report["violations"].append(msg)
        print("[OK] Unique constraint checks completed.")
        
        # 4. Specific relationship checks (e.g. sales product_id must exist in products)
        print("Checking explicit logical relationships...")
        rels = [
            ("sales", "product_id", "products", "id"),
            ("inventory", "product_id", "products", "id"),
            ("forecasts", "product_id", "products", "id"),
            ("recommendations", "product_id", "products", "id"),
        ]
        for src_table, src_col, dest_table, dest_col in rels:
            query = f"SELECT COUNT(*) FROM {src_table} s LEFT JOIN {dest_table} d ON s.{src_col} = d.{dest_col} WHERE d.{dest_col} IS NULL AND s.{src_col} IS NOT NULL"
            try:
                invalid_count = db.execute(text(query)).scalar()
                if invalid_count > 0:
                    msg = f"Found {invalid_count} records in {src_table} with invalid {src_col} referencing {dest_table}.{dest_col}"
                    print(f"[FAIL] {msg}")
                    report["violations"].append(msg)
            except Exception as e:
                print(f"[WARN] Could not check relationship {src_table}.{src_col} -> {dest_table}.{dest_col}: {e}")
                
    except Exception as e:
        print(f"[FAIL] Database Integrity check failed: {e}")
        report["violations"].append(f"Exception during tests: {str(e)}")
    finally:
        db.close()
        
    # Save report
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    with open(os.path.join(reports_dir, "db_integrity_report.json"), "w") as f:
        json.dump(report, f, indent=4)
        
    print(f"\nDatabase Integrity Verification completed. Violations found: {len(report['violations'])}")
    return len(report["violations"]) == 0

if __name__ == "__main__":
    if test_db_integrity():
        sys.exit(0)
    else:
        sys.exit(1)
