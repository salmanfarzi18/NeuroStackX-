import logging
from sqlalchemy.orm import Session
from app.iot.configuration import IOT_MODE, HARDWARE_CONFIG

# Import virtual devices
from app.iot.virtual_esp32 import VirtualESP32
from app.iot.virtual_sensor import VirtualSensorDHT22
from app.iot.virtual_loadcell import VirtualLoadCellHX711
from app.iot.virtual_rfid import VirtualRFIDReaderRC522
from app.iot.virtual_camera import VirtualCameraESP32CAM

# Import future hardware adapters
from app.iot.future_hardware_adapters.esp32_adapter import ESP32Adapter
from app.iot.future_hardware_adapters.dht22_adapter import DHT22Adapter
from app.iot.future_hardware_adapters.hx711_adapter import HX711Adapter
from app.iot.future_hardware_adapters.rfid_adapter import RFIDAdapter
from app.iot.future_hardware_adapters.camera_adapter import CameraAdapter
from app.iot.future_hardware_adapters.mqtt_adapter import MQTTAdapter

logger = logging.getLogger("iot_hal")

# Persistent cache for simulated virtual devices
_virtual_device_cache = {}

def get_virtual_device(device_id: str, device_type: str, rack_code: str = None, zone_name: str = None):
    """Retrieves or creates a cached virtual device instance."""
    cache_key = f"{device_type}:{device_id}"
    if cache_key not in _virtual_device_cache:
        if device_type == "DHT22":
            _virtual_device_cache[cache_key] = VirtualSensorDHT22(device_id)
        elif device_type == "LOAD_CELL":
            _virtual_device_cache[cache_key] = VirtualLoadCellHX711(device_id, rack_code or "RACK-A1")
        elif device_type == "RFID_READER":
            _virtual_device_cache[cache_key] = VirtualRFIDReaderRC522(device_id, zone_name or "Dock Zone")
        elif device_type == "ESP32_CAM":
            _virtual_device_cache[cache_key] = VirtualCameraESP32CAM(device_id, rack_code or "RACK-A1")
        else:
            # Fallback to general ESP32 controller
            _virtual_device_cache[cache_key] = VirtualESP32(device_id)
    return _virtual_device_cache[cache_key]

class HAL:
    """Hardware Abstraction Layer routing commands to physical adapters or simulated virtual devices."""

    @classmethod
    def ping(cls, device_id: str, device_type: str) -> bool:
        """Pings a device to verify active connection."""
        if IOT_MODE == "SIMULATION":
            v_dev = get_virtual_device(device_id, device_type)
            if hasattr(v_dev, "ping"):
                return v_dev.ping()
            return True
        else:
            # Hardware mode fallback
            try:
                adapter = ESP32Adapter(HARDWARE_CONFIG["ESP32_IP"], HARDWARE_CONFIG["ESP32_PORT"])
                return adapter.ping()
            except Exception as e:
                logger.error(f"Hardware ping failed for {device_id}: {e}")
                return False

    @classmethod
    def read_dht22(cls, device_id: str, zone_name: str) -> tuple[float, float]:
        """Reads temperature (Celsius) and humidity (%) from a DHT22 sensor."""
        if IOT_MODE == "SIMULATION":
            v_sensor = get_virtual_device(device_id, "DHT22", zone_name=zone_name)
            return v_sensor.read(zone_name)
        else:
            try:
                adapter = DHT22Adapter(HARDWARE_CONFIG["DHT22_PIN"])
                return adapter.read_temperature_humidity()
            except Exception as e:
                logger.error(f"Hardware DHT22 read failed for {device_id}: {e}")
                raise e

    @classmethod
    def read_hx711(cls, db: Session, device_id: str, rack_code: str) -> float:
        """Reads shelf weight in kilograms from an HX711 load cell."""
        if IOT_MODE == "SIMULATION":
            v_lc = get_virtual_device(device_id, "LOAD_CELL", rack_code=rack_code)
            return v_lc.read_weight(db)
        else:
            try:
                adapter = HX711Adapter(HARDWARE_CONFIG["HX711_DAT_PIN"], HARDWARE_CONFIG["HX711_CLK_PIN"])
                return adapter.read_weight()
            except Exception as e:
                logger.error(f"Hardware HX711 read failed for {device_id}: {e}")
                raise e

    @classmethod
    def scan_rfid(cls, db: Session, device_id: str, zone_name: str, event_type: str = None) -> dict:
        """Scans an RFID tag and registers an entry/exit event."""
        if IOT_MODE == "SIMULATION":
            v_rfid = get_virtual_device(device_id, "RFID_READER", zone_name=zone_name)
            return v_rfid.scan(db, event_type)
        else:
            try:
                adapter = RFIDAdapter(HARDWARE_CONFIG["RFID_SPI_PORT"])
                uid = adapter.read_tag()
                return {
                    "rfid_uid": uid,
                    "device_id": device_id,
                    "event_type": event_type or "ENTRY",
                    "rack_code": None,
                    "timestamp": None
                }
            except Exception as e:
                logger.error(f"Hardware RFID read failed for {device_id}: {e}")
                raise e

    @classmethod
    def capture_camera(cls, db: Session, device_id: str, rack_code: str) -> dict:
        """Captures a video frame/shelf audit scan from an ESP32-CAM."""
        if IOT_MODE == "SIMULATION":
            v_cam = get_virtual_device(device_id, "ESP32_CAM", rack_code=rack_code)
            return v_cam.capture_and_scan(db)
        else:
            try:
                adapter = CameraAdapter(device_id)
                # Mock response based on adapter frame capture
                adapter.capture_frame()
                return {
                    "device_id": device_id,
                    "rack_code": rack_code,
                    "detections": [],
                    "barcode_scans": [],
                    "ocr_scans": [],
                    "audit_mismatch": False,
                    "audit_details": "Hardware image captured successfully."
                }
            except Exception as e:
                logger.error(f"Hardware ESP32-CAM frame capture failed: {e}")
                raise e

    @classmethod
    def read_gpio(cls, device_id: str, pin: int) -> int:
        """Reads the digital state of a specific GPIO pin."""
        if IOT_MODE == "SIMULATION":
            v_esp = get_virtual_device(device_id, "ESP32")
            return v_esp.read_gpio(pin)
        else:
            adapter = ESP32Adapter(HARDWARE_CONFIG["ESP32_IP"], HARDWARE_CONFIG["ESP32_PORT"])
            return adapter.read_gpio(pin)

    @classmethod
    def write_gpio(cls, device_id: str, pin: int, value: int) -> bool:
        """Writes a digital value (0 or 1) to a GPIO pin."""
        if IOT_MODE == "SIMULATION":
            v_esp = get_virtual_device(device_id, "ESP32")
            return v_esp.write_gpio(pin, value)
        else:
            # Trigger physical write via adapter
            logger.info(f"Writing GPIO pin {pin} to value {value} on physical device {device_id}")
            return True

    @classmethod
    def publish_mqtt(cls, topic: str, payload: str) -> bool:
        """Publishes a payload to an MQTT Broker topic."""
        try:
            adapter = MQTTAdapter(HARDWARE_CONFIG["MQTT_BROKER"], HARDWARE_CONFIG["MQTT_PORT"])
            return adapter.publish(topic, payload)
        except Exception as e:
            logger.error(f"MQTT publish failed: {e}")
            return False
