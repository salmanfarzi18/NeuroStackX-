import sys
import os
import uuid
import time
from datetime import datetime

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, base_dir)

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.iot.ingestion import IngestionGateway
from app.models.models import IoTDevice, Product, WarehouseTransferItem, SensorAnomaly, ExecutiveDecision

def test_iot_scenarios():
    db: Session = SessionLocal()
    gateway = IngestionGateway(db)
    
    print("=== STARTING IOT PHASE 6 TESTS ===")
    
    # Setup test devices
    dht_id = "DHT-TEST-1"
    rfid_id = "RFID-TEST-1"
    
    for d_id, d_type in [(dht_id, "DHT22"), (rfid_id, "RFID_READER")]:
        d = db.query(IoTDevice).filter(IoTDevice.device_id == d_id).first()
        if not d:
            # Generate a unique hex string for the mac address based on the device ID
            unique_hex = str(uuid.uuid4().hex)[:6]
            d = IoTDevice(
                device_id=d_id,
                device_name=f"Test {d_type}",
                device_type=d_type,
                mode="SIMULATION",
                status="Online",
                warehouse_zone="Zone A",
                mac_address=f"00:11:22:{unique_hex[:2]}:{unique_hex[2:4]}:{unique_hex[4:6]}"
            )
            db.add(d)
    db.commit()
    
    # 1. Device Authentication: Unknown Device
    print("\n--- Test 1: Unknown Device ---")
    res = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": "UNKNOWN_DEV",
        "sensor_type": "TEMPERATURE",
        "value": 20.0,
        "unit": "C"
    })
    assert res is None, "Unknown device should be rejected"
    print("PASS: Unknown device rejected")
    
    # 2. Device Authentication: Wrong API Key (using non-simulated mode to enforce)
    print("\n--- Test 2: Wrong API Key ---")
    dht = db.query(IoTDevice).filter(IoTDevice.device_id == dht_id).first()
    dht.mode = "HARDWARE"
    db.commit()
    
    res = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": dht_id,
        "api_key": "wrong-key",
        "sensor_type": "TEMPERATURE",
        "value": 20.0,
        "unit": "C"
    })
    assert res is None, "Wrong API key should be rejected"
    print("PASS: Wrong API key rejected")
    
    # Restore mode for other tests
    dht.mode = "SIMULATION"
    db.commit()
    
    # 3. Device Authorization: Inactive Device
    print("\n--- Test 3: Inactive Device ---")
    dht.status = "Offline"
    db.commit()
    res = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": dht_id,
        "sensor_type": "TEMPERATURE",
        "value": 20.0,
        "unit": "C"
    })
    assert res is None, "Inactive device should be rejected"
    print("PASS: Inactive device rejected")
    dht.status = "Online"
    db.commit()
    
    # 4. Device Authorization: Unauthorized Zone
    print("\n--- Test 4: Unauthorized Zone ---")
    res = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": dht_id,
        "zone_id": "Zone B",
        "sensor_type": "TEMPERATURE",
        "value": 20.0,
        "unit": "C"
    })
    assert res is None, "Unauthorized zone should be rejected"
    print("PASS: Unauthorized zone rejected")
    
    # 5. Temperature Anomaly & Agent Routing
    print("\n--- Test 5: Temperature Anomaly Routing ---")
    anomaly_count_before = db.query(SensorAnomaly).count()
    res = gateway.ingest_sensor_event({
        "event_id": str(uuid.uuid4()),
        "event_type": "SENSOR_READING",
        "device_id": dht_id,
        "zone_id": "Zone A",
        "sensor_type": "TEMPERATURE",
        "value": 90.0, # HIGH severity > TEMP_MAX
        "unit": "C"
    })
    assert res is not None, "Valid event should be accepted"
    anomaly_count_after = db.query(SensorAnomaly).count()
    assert anomaly_count_after > anomaly_count_before, "Anomaly should be created"
    
    # Check if ExecutiveDecision was created
    dec = db.query(ExecutiveDecision).order_by(ExecutiveDecision.id.desc()).first()
    assert dec is not None, "ExecutiveDecision should be created for High anomaly"
    print(f"PASS: Anomaly created and routed to Executive Brain (Decision ID: {dec.id})")
    
    # 6. Authorized vs Unauthorized RFID Movement
    print("\n--- Test 6: RFID Movement ---")
    p = db.query(Product).first()
    if p:
        p.rack_location = "Rack A1"
        db.commit()
        
        # Test Unauthorized
        print("Testing Unauthorized Movement...")
        res = gateway.ingest_rfid_event({
            "event_id": str(uuid.uuid4()),
            "event_type": "RFID_DETECTED",
            "device_id": rfid_id,
            "rfid_uid": "TAG-123",
            "action": "TAG_DETECTED",
            "product_id": p.id,
            "zone_id": "Zone A",
            "rack_code": "Rack C4", # Different rack
            "confidence": 0.99
        })
        anomaly = db.query(SensorAnomaly).filter(SensorAnomaly.type == "UNAUTHORIZED_RFID_MOVEMENT").order_by(SensorAnomaly.id.desc()).first()
        assert anomaly is not None, "Unauthorized movement anomaly should be created"
        print("PASS: Unauthorized movement detected")
        
        # Test Authorized
        print("Testing Authorized Movement...")
        from app.models.models import ProcurementPlan
        proc = ProcurementPlan(
            product_id=p.id,
            quantity=10,
            status="Pending"
        )
        db.add(proc)
        db.commit()
        
        res2 = gateway.ingest_rfid_event({
            "event_id": str(uuid.uuid4()),
            "event_type": "RFID_DETECTED",
            "device_id": rfid_id,
            "rfid_uid": "TAG-456",
            "action": "TAG_DETECTED",
            "product_id": p.id,
            "zone_id": "Zone A",
            "rack_code": "Rack D5",
            "confidence": 0.99
        })
        # Rack should update to D5
        db.refresh(p)
        assert p.rack_location == "Rack D5", "Rack location should update for authorized movement"
        print("PASS: Authorized movement allowed")
        
    print("\n=== ALL IOT PHASE 6 TESTS PASSED ===")

if __name__ == "__main__":
    test_iot_scenarios()
