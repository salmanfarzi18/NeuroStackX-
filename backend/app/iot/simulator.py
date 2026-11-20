import time
import math
import requests
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("iot_simulator")

# Deterministic patterns
def get_deterministic_temperature(hour: int, minute: int) -> float:
    """Returns a deterministic temperature based on time of day (sine wave)."""
    # 24h cycle, lowest at 4am, highest at 16 (4pm)
    time_val = hour + (minute / 60.0)
    # Map 0-24 to 0-2pi
    rad = ((time_val - 10) / 24.0) * (2 * math.pi)
    base = 22.0
    amplitude = 3.0
    return round(base + math.sin(rad) * amplitude, 2)

def get_deterministic_humidity(hour: int, minute: int) -> float:
    """Returns a deterministic humidity (inverse of temp)."""
    # Inverse of temp
    time_val = hour + (minute / 60.0)
    rad = ((time_val - 10) / 24.0) * (2 * math.pi)
    base = 45.0
    amplitude = -10.0
    return round(base + math.sin(rad) * amplitude, 2)

def simulate_reading():
    now = datetime.utcnow()
    temp = get_deterministic_temperature(now.hour, now.minute)
    humid = get_deterministic_humidity(now.hour, now.minute)
    
    # Ingest temperature
    try:
        requests.post("http://127.0.0.1:8000/iot/ingest", json={
            "device_id": "ENV-ZONE-A-01",
            "reading_type": "temperature",
            "value": temp,
            "timestamp": now.isoformat() + "Z"
        }, timeout=2)
        
        requests.post("http://127.0.0.1:8000/iot/ingest", json={
            "device_id": "ENV-ZONE-A-01",
            "reading_type": "humidity",
            "value": humid,
            "timestamp": now.isoformat() + "Z"
        }, timeout=2)
        logger.info(f"Ingested deterministic temp {temp}C, humid {humid}%")
    except Exception as e:
        logger.error(f"Failed to ingest: {e}")

def start_simulator():
    scheduler = BackgroundScheduler()
    scheduler.add_job(simulate_reading, 'interval', seconds=60) # every minute
    scheduler.start()
    logger.info("Deterministic IoT Simulator started.")
    
if __name__ == "__main__":
    simulate_reading()
    start_simulator()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Simulator stopped.")
