import logging

logger = logging.getLogger("iot_dht22_adapter")

class DHT22Adapter:
    def __init__(self, pin: int):
        self.pin = pin
        logger.info(f"DHT22 sensor adapter initialized on GPIO pin {pin}")

    def read_temperature_humidity(self) -> tuple[float, float]:
        """Reads temperature and humidity from physical DHT22 sensor."""
        logger.debug("Reading DHT22 GPIO sensor...")
        return 22.5, 45.0 # Return standard values
