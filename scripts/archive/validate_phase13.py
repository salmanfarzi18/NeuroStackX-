import os
import sys
from datetime import datetime, timedelta

# Adjust path to import backend app
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend')
sys.path.append(backend_dir)
os.chdir(backend_dir)

from app.core.database import SessionLocal
from app.models.models import (
    Product, ProductBatch, WarehouseRack, RackProduct, WarehouseZone,
    DigitalTwinEvent, WarehouseHealthStatistics, VisionAudit
)
from app.agents.digital_twin_agent.service import DigitalTwinService
from app.services.rag_retriever import RAGRetriever

def run_validation():
    print("==================================================")
    print("NSX PHASE 13 WAREHOUSE DIGITAL TWIN VALIDATION")
    print("==================================================")
    
    db = SessionLocal()
    service = DigitalTwinService(db)
    retriever = RAGRetriever(db)
    
    scenarios_passed = {
        "Scenario 1 (Rack utilization WARNING at 90%)": False,
        "Scenario 2 (RACK_OVERLOAD event at 110%)": False,
        "Scenario 3 (INVENTORY_MISMATCH digital twin event)": False,
        "Scenario 4 (MISSING_PRODUCT event when detected quantity is 0)": False,
        "Scenario 5 (Grounded chatbot answers)": False
    }

    try:
        # Initialize racks and zones first
        print("Initializing layout racks and functional zones...")
        service.initialize_racks_and_zones()
        
        # Get a test product and rack
        product = db.query(Product).first()
        if not product:
            print("[ERR] Error: No products found in the database.")
            return
        
        rack = db.query(WarehouseRack).filter(WarehouseRack.rack_code == "A1").first()
        if not rack:
            print("[ERR] Error: Rack A1 not found.")
            return

        print(f"Using test product: {product.name} (ID: {product.id})")
        print(f"Using test rack: {rack.rack_name} (Code: {rack.rack_code})")

        # ----------------------------------------------------
        # SCENARIO 1: Rack utilization WARNING at 90%
        # ----------------------------------------------------
        print("\n--- Running Scenario 1: Rack utilization WARNING at 90% ---")
        
        # Clean previous products mapped to A1
        db.query(RackProduct).filter(RackProduct.rack_id == rack.id).delete()
        db.commit()

        # Set capacity to 100 and stored quantity to 90
        rack.capacity = 100
        db.commit()

        rp1 = RackProduct(
            rack_id=rack.id,
            product_id=product.id,
            quantity=90
        )
        db.add(rp1)
        db.commit()

        # Run pipeline
        service.run_pipeline()

        # Reload rack
        db.refresh(rack)
        print(f"Rack A1 utilization: {rack.current_utilization}/{rack.capacity} ({rack.utilization_percentage}%)")
        print(f"Rack A1 status: {rack.status}, health score: {rack.health_score}")

        if rack.status == "WARNING" and rack.utilization_percentage == 90.0:
            print("[OK] Scenario 1 Passed: Rack utilization warning updated correctly.")
            scenarios_passed["Scenario 1 (Rack utilization WARNING at 90%)"] = True
        else:
            print(f"[ERR] Scenario 1 Failed. Status: {rack.status}")

        # ----------------------------------------------------
        # SCENARIO 2: RACK_OVERLOAD event at 110%
        # ----------------------------------------------------
        print("\n--- Running Scenario 2: RACK_OVERLOAD event at 110% ---")
        
        # Clear previous events
        db.query(DigitalTwinEvent).filter(DigitalTwinEvent.event_type == "RACK_OVERLOAD").delete()
        db.commit()

        # Set stored quantity to 110
        rp1.quantity = 110
        db.commit()

        # Run pipeline
        service.run_pipeline()

        # Reload rack
        db.refresh(rack)
        print(f"Rack A1 utilization: {rack.current_utilization}/{rack.capacity} ({rack.utilization_percentage}%)")
        print(f"Rack A1 status: {rack.status}, health score: {rack.health_score}")

        # Query digital twin event
        overload_event = db.query(DigitalTwinEvent).filter(
            DigitalTwinEvent.event_type == "RACK_OVERLOAD",
            DigitalTwinEvent.rack_id == rack.id
        ).order_by(DigitalTwinEvent.created_at.desc()).first()

        if rack.status == "OVERLOADED" and overload_event is not None:
            print("[OK] Scenario 2 Passed: Rack overloaded and event registered.")
            print(f"Event logged: {overload_event.description}")
            scenarios_passed["Scenario 2 (RACK_OVERLOAD event at 110%)"] = True
        else:
            print(f"[ERR] Scenario 2 Failed. Status: {rack.status}, Event: {overload_event}")

        # ----------------------------------------------------
        # SCENARIO 3: INVENTORY_MISMATCH digital twin event
        # ----------------------------------------------------
        print("\n--- Running Scenario 3: INVENTORY_MISMATCH Event ---")
        
        # Clear previous mismatch audits & events
        db.query(DigitalTwinEvent).filter(DigitalTwinEvent.event_type == "INVENTORY_MISMATCH").delete()
        db.query(VisionAudit).filter(VisionAudit.product_id == product.id).delete()
        db.commit()

        # Inject mismatched vision audit
        audit = VisionAudit(
            product_id=product.id,
            product_name=product.name,
            database_quantity=100,
            detected_quantity=80,
            difference=-20,
            status="MISMATCH"
        )
        db.add(audit)
        db.commit()

        # Run pipeline
        service.run_pipeline()

        # Verify event
        mismatch_event = db.query(DigitalTwinEvent).filter(
            DigitalTwinEvent.event_type == "INVENTORY_MISMATCH",
            DigitalTwinEvent.product_id == product.id
        ).first()

        if mismatch_event:
            print("[OK] Scenario 3 Passed: Inventory mismatch event logged.")
            print(f"Event logged: {mismatch_event.description}")
            scenarios_passed["Scenario 3 (INVENTORY_MISMATCH digital twin event)"] = True
        else:
            print("[ERR] Scenario 3 Failed. No mismatch event found.")

        # ----------------------------------------------------
        # SCENARIO 4: MISSING_PRODUCT event when detected quantity is 0
        # ----------------------------------------------------
        print("\n--- Running Scenario 4: MISSING_PRODUCT Event ---")
        
        # Clear previous missing product events & audits
        db.query(DigitalTwinEvent).filter(DigitalTwinEvent.event_type == "MISSING_PRODUCT").delete()
        db.query(VisionAudit).filter(VisionAudit.product_id == product.id).delete()
        db.commit()

        # Inject a missing product vision audit
        audit_missing = VisionAudit(
            product_id=product.id,
            product_name=product.name,
            database_quantity=50,
            detected_quantity=0,
            difference=-50,
            status="MISMATCH"
        )
        db.add(audit_missing)
        db.commit()

        # Run pipeline
        service.run_pipeline()

        # Verify event
        missing_event = db.query(DigitalTwinEvent).filter(
            DigitalTwinEvent.event_type == "MISSING_PRODUCT",
            DigitalTwinEvent.product_id == product.id
        ).first()

        if missing_event:
            print("[OK] Scenario 4 Passed: Missing product event logged.")
            print(f"Event logged: {missing_event.description}")
            scenarios_passed["Scenario 4 (MISSING_PRODUCT event when detected quantity is 0)"] = True
        else:
            print("[ERR] Scenario 4 Failed. No missing product event found.")

        # ----------------------------------------------------
        # SCENARIO 5: Grounded chatbot answers
        # ----------------------------------------------------
        print("\n--- Running Scenario 5: RAG Grounding & Chatbot ---")
        
        query = "Show warehouse health and overloaded racks"
        context, sources = retriever.retrieve_context(query)
        
        print(f"Query: '{query}'")
        print(f"Sources returned: {sources}")
        
        has_stats_source = "Warehouse Health Statistics Table" in sources
        has_racks_source = "Warehouse Racks Database" in sources
        has_events_source = "Digital Twin Events Table" in sources

        if has_stats_source or has_racks_source or has_events_source:
            print("[OK] Scenario 5 Passed: Chatbot retriever is grounded in Digital Twin database records.")
            scenarios_passed["Scenario 5 (Grounded chatbot answers)"] = True
        else:
            print("[ERR] Scenario 5 Failed: Digital Twin sources not fetched in retriever context.")
            print(f"Context fetched: {context[:300]}...")

    except Exception as e:
        print(f"[ERR] Validation crashed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

    print("\n==================================================")
    print("VERIFICATION REPORT SUMMARY")
    print("==================================================")
    all_passed = True
    for scenario, passed in scenarios_passed.items():
        status_str = "PASSED" if passed else "FAILED"
        print(f"{scenario}: {status_str}")
        if not passed:
            all_passed = False

    # Generate Markdown Report
    report_path = "phase13_master_validation_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Phase 13 Master Validation Report\n\n")
        f.write("## Validation Results\n")
        for scenario, passed in scenarios_passed.items():
            f.write(f"- {scenario}: {'✅ PASSED' if passed else '❌ FAILED'}\n")
        
        f.write("\n## Scenario Execution Details\n\n")
        f.write("### 1. Rack Utilization Warning (90% capacity)\n")
        f.write("When a rack's space utilization reaches 81% - 95%, the status automatically updates to `WARNING` in the virtual layout.\n\n")
        
        f.write("### 2. Rack Overload Event (110% capacity)\n")
        f.write("When a rack's space utilization exceeds 100% capacity, the status flags as `OVERLOADED` and automatically logs a `RACK_OVERLOAD` alert in the Digital Twin event center.\n\n")
        
        f.write("### 3. Inventory Mismatch Alert\n")
        f.write("When the database inventory quantity deviates from physical webcam counts, an `INVENTORY_MISMATCH` digital twin event is created to notify warehouse managers.\n\n")
        
        f.write("### 4. Missing Product Alert\n")
        f.write("When the camera detects a product quantity of 0 on physical shelves while the DB reports remaining quantity, it triggers a `MISSING_PRODUCT` critical warning.\n\n")
        
        f.write("### 5. Grounded Chatbot Answers\n")
        f.write("The Executive AI RAG retriever is grounded directly in real-time digital twin statistics, racks status, zone health, and event logs, providing correct sources for natural language queries.\n\n")

        if all_passed:
            f.write("## FINAL RESULT\n\nPHASE 13 DIGITAL TWIN ENGINE APPROVED ✅\n")
            print("\nPHASE 13 DIGITAL TWIN ENGINE APPROVED [OK]")
        else:
            f.write("## FINAL RESULT\n\nPHASE 13 DIGITAL TWIN ENGINE REJECTED ❌\n")
            print("\nPHASE 13 DIGITAL TWIN ENGINE REJECTED [FAIL]")

if __name__ == "__main__":
    run_validation()
