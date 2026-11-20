import logging
from sqlalchemy.orm import Session
from app.models.models import IoTDevice
from app.iot.device_registry import register_device

logger = logging.getLogger("iot_device_manager")

DEFAULT_DEVICES = [
    {
        "device_id": "GATEWAY-01",
        "device_name": "Raspberry Pi Central Gateway",
        "device_type": "RASPI",
        "mac_address": "00:B0:D0:63:C2:20",
        "ip_address": "192.168.1.5",
        "warehouse_zone": "Central Server Room",
        "status": "Online"
    },
    {
        "device_id": "DHT22-COLD-01",
        "device_name": "Cold Storage Temperature/Humidity Sensor",
        "device_type": "DHT22",
        "mac_address": "00:B0:D0:63:C2:21",
        "ip_address": "192.168.1.11",
        "warehouse_zone": "Cold Storage Zone",
        "status": "Online"
    },
    {
        "device_id": "DHT22-GEN-01",
        "device_name": "General Warehouse Temperature/Humidity Sensor",
        "device_type": "DHT22",
        "mac_address": "00:B0:D0:63:C2:22",
        "ip_address": "192.168.1.12",
        "warehouse_zone": "General Zone",
        "status": "Online"
    },
    {
        "device_id": "CAM-RACK-A1",
        "device_name": "ESP32-CAM Rack A1 Shelf Camera",
        "device_type": "ESP32_CAM",
        "mac_address": "00:B0:D0:63:C2:23",
        "ip_address": "192.168.1.13",
        "warehouse_zone": "General Zone",
        "rack_code": "RACK-A1",
        "status": "Online"
    },
    {
        "device_id": "CAM-RACK-B2",
        "device_name": "ESP32-CAM Rack B2 Shelf Camera",
        "device_type": "ESP32_CAM",
        "mac_address": "00:B0:D0:63:C2:24",
        "ip_address": "192.168.1.14",
        "warehouse_zone": "Cold Storage Zone",
        "rack_code": "RACK-B2",
        "status": "Online"
    },
    {
        "device_id": "LC-RACK-A1",
        "device_name": "HX711 Load Cell Rack A1 Weigh-Scale",
        "device_type": "LOAD_CELL",
        "mac_address": "00:B0:D0:63:C2:25",
        "ip_address": "192.168.1.15",
        "warehouse_zone": "General Zone",
        "rack_code": "RACK-A1",
        "status": "Online"
    },
    {
        "device_id": "LC-RACK-B2",
        "device_name": "HX711 Load Cell Rack B2 Weigh-Scale",
        "device_type": "LOAD_CELL",
        "mac_address": "00:B0:D0:63:C2:26",
        "ip_address": "192.168.1.16",
        "warehouse_zone": "Cold Storage Zone",
        "rack_code": "RACK-B2",
        "status": "Online"
    },
    {
        "device_id": "RFID-ENTRY-01",
        "device_name": "RFID Entrance Gate RC522 Reader",
        "device_type": "RFID_READER",
        "mac_address": "00:B0:D0:63:C2:27",
        "ip_address": "192.168.1.17",
        "warehouse_zone": "Dock Entry Zone",
        "status": "Online"
    },
    {
        "device_id": "RFID-EXIT-01",
        "device_name": "RFID Exit Gate RC522 Reader",
        "device_type": "RFID_READER",
        "mac_address": "00:B0:D0:63:C2:28",
        "ip_address": "192.168.1.18",
        "warehouse_zone": "Dock Exit Zone",
        "status": "Online"
    },
    {
        "device_id": "ESP32-CTRL-01",
        "device_name": "General ESP32 Pin Controller",
        "device_type": "ESP32",
        "mac_address": "00:B0:D0:63:C2:29",
        "ip_address": "192.168.1.19",
        "warehouse_zone": "General Zone",
        "status": "Online"
    }
]

def bootstrap_devices(db: Session):
    """Checks if IoT devices are in the DB. If not, populates defaults."""
    count = db.query(IoTDevice).count()
    if count == 0:
        logger.info("No IoT devices found in DB. Bootstrapping defaults...")
        for dev in DEFAULT_DEVICES:
            register_device(db, dev)
        logger.info("IoT Devices bootstrapping completed.")
    else:
        logger.debug(f"{count} IoT devices already exist in the database.")

def assign_device_to_zone(db: Session, device_id: str, zone_name: str, rack_code: str = None) -> IoTDevice:
    """Assigns or updates a device's zone and rack code."""
    device = db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()
    if not device:
        logger.error(f"Cannot assign location: device {device_id} not found.")
        return None
    
    device.warehouse_zone = zone_name
    device.rack_code = rack_code
    db.commit()
    db.refresh(device)
    logger.info(f"Assigned Device {device_id} to zone '{zone_name}' (Rack: {rack_code})")
    return device
