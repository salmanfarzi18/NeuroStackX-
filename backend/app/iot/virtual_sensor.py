import random
from app.iot.virtual_environment import VirtualEnvironment

class VirtualSensorDHT22:
    """Simulates a DHT22 temperature and humidity sensor."""
    
    def __init__(self, device_id: str):
        self.device_id = device_id
        self.failure_rate = 0.01 # 1% chance of misread

    def read(self, zone_name: str) -> tuple[float, float]:
        """Simulates reading temperature and humidity."""
        if random.random() < self.failure_rate:
            raise IOError(f"DHT22 sensor {self.device_id} communication error.")
        
        return VirtualEnvironment.get_reading(zone_name)
