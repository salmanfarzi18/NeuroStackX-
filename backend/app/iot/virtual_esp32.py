import random

class VirtualESP32:
    """Simulates a generic ESP32 controller with digital/analog GPIO pins and battery/signal simulation."""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.gpio_pins = {pin: 0 for pin in range(40)} # 40 pins, default LOW (0)
        self.failure_rate = 0.001

    def ping(self) -> bool:
        """Pings the virtual ESP32 device."""
        if random.random() < self.failure_rate:
            return False
        return True

    def read_gpio(self, pin: int) -> int:
        """Reads digital value from a GPIO pin."""
        if pin not in self.gpio_pins:
            raise ValueError(f"Pin {pin} is out of bounds for ESP32.")
        
        # Simulating floating pin noise or fixed value
        return self.gpio_pins[pin]

    def write_gpio(self, pin: int, value: int) -> bool:
        """Writes digital value to a GPIO pin."""
        if pin not in self.gpio_pins:
            raise ValueError(f"Pin {pin} is out of bounds for ESP32.")
        if value not in (0, 1):
            raise ValueError("GPIO value must be 0 (LOW) or 1 (HIGH).")
        
        self.gpio_pins[pin] = value
        return True

    @staticmethod
    def get_signal_strength(current_rssi: float) -> float:
        """Simulates WiFi signal strength fluctuation (RSSI values from -90 to -30 dBm)."""
        drift = random.uniform(-2.0, 2.0)
        new_rssi = current_rssi + drift
        # Clamp between -90 (worst) and -30 (best)
        return round(max(-90.0, min(-30.0, new_rssi)), 1)

    @staticmethod
    def get_battery_level(current_battery: float) -> float:
        """Simulates battery level draining slowly over time (-0.1% drift per check)."""
        if current_battery <= 0:
            return 0.0
        
        # 0.05% chance to recharge (simulating plug-in event)
        if random.random() < 0.0005:
            return 100.0
            
        drain = random.uniform(0.0, 0.05)
        new_battery = current_battery - drain
        return round(max(0.0, new_battery), 2)
