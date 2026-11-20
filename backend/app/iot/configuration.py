import os

# IoT Mode configuration
# Options: "SIMULATION", "HARDWARE", "HYBRID"
IOT_MODE = os.getenv("IOT_MODE", "SIMULATION")

# Threshold configurations for environment sensors
TEMP_MIN = 15.0  # Celsius
TEMP_MAX = 35.0  # Celsius (alerts above this)

HUMID_MIN = 20.0 # Percentage
HUMID_MAX = 70.0 # Percentage (alerts above this)

# Weight thresholds for racks (KG)
RACK_WEIGHT_MAX = 1000.0  # Alerts if load cell reports above this

# Hardware adapters mapping (for future mode)
HARDWARE_CONFIG = {
    "ESP32_IP": "192.168.1.100",
    "ESP32_PORT": 80,
    "MQTT_BROKER": "broker.hivemq.com",
    "MQTT_PORT": 1883,
    "RFID_SPI_PORT": 0,
    "DHT22_PIN": 4,
    "HX711_DAT_PIN": 5,
    "HX711_CLK_PIN": 6
}
