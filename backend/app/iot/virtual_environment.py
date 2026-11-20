import math
import random
from datetime import datetime

class VirtualEnvironment:
    """Simulates background ambient temperature and humidity for various warehouse zones."""
    
    ZONE_PROFILES = {
        "Cold Storage Zone": {
            "temp_base": 4.0,       # Base temperature (C)
            "temp_amplitude": 1.5,  # Diurnal variation amplitude
            "humid_base": 85.0,     # Base humidity (%)
            "humid_amplitude": 5.0,
            "temp_noise": 0.2,
            "humid_noise": 1.0
        },
        "General Zone": {
            "temp_base": 22.0,
            "temp_amplitude": 3.0,
            "humid_base": 45.0,
            "humid_amplitude": 8.0,
            "temp_noise": 0.3,
            "humid_noise": 1.5
        },
        "Dock Entry Zone": {
            "temp_base": 24.0,
            "temp_amplitude": 5.0,  # Highly affected by outdoor temperature
            "humid_base": 50.0,
            "humid_amplitude": 12.0,
            "temp_noise": 0.5,
            "humid_noise": 2.0
        },
        "Dock Exit Zone": {
            "temp_base": 24.0,
            "temp_amplitude": 5.0,
            "humid_base": 50.0,
            "humid_amplitude": 12.0,
            "temp_noise": 0.5,
            "humid_noise": 2.0
        },
        "Central Server Room": {
            "temp_base": 18.0,
            "temp_amplitude": 0.5,  # Strictly air-conditioned
            "humid_base": 35.0,
            "humid_amplitude": 2.0,
            "temp_noise": 0.1,
            "humid_noise": 0.5
        }
    }

    @classmethod
    def get_reading(cls, zone_name: str) -> tuple[float, float]:
        """Calculates current temperature and humidity for a zone using a diurnal cycle."""
        profile = cls.ZONE_PROFILES.get(zone_name)
        if not profile:
            # Fallback profile
            profile = {
                "temp_base": 20.0,
                "temp_amplitude": 2.0,
                "humid_base": 50.0,
                "humid_amplitude": 5.0,
                "temp_noise": 0.3,
                "humid_noise": 1.0
            }

        # Calculate time of day fraction [0, 2*pi]
        now = datetime.now()
        hours = now.hour + now.minute / 60.0 + now.second / 3600.0
        time_factor = math.sin((hours / 24.0) * 2 * math.pi - math.pi / 2) # Low at 6 AM, high at 6 PM

        # Calculate base values
        temp = profile["temp_base"] + profile["temp_amplitude"] * time_factor
        humid = profile["humid_base"] + profile["humid_amplitude"] * time_factor

        # Add random noise
        temp += random.uniform(-profile["temp_noise"], profile["temp_noise"])
        humid += random.uniform(-profile["humid_noise"], profile["humid_noise"])

        return round(temp, 2), round(humid, 2)
