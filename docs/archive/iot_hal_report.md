# Phase 15A - Hardware Abstraction Layer (HAL) Diagnostic Report

**Validated At:** 2026-07-05 14:01:04  
**HAL Interface Status:** 🟢 **PASS**

## HAL Architecture Overview

The HAL (`backend/app/iot/hal.py`) acts as the single gateway for all sensor and controller operations in NeuroStackX. 
It wraps:
- **DHT22 Adapter / Simulation**: Fetches ambient conditions.
- **HX711 Load Cell / Simulation**: Computes live load weights.
- **RC522 RFID / Simulation**: Simulates card scanning.
- **ESP32-CAM / Simulation**: Performs shelf image captures.
- **ESP32 Controller / Simulation**: Handles digital inputs/outputs (GPIO).

## Configuration Map

Adapters are bound using configurations in `backend/app/iot/configuration.py`:
- `IOT_MODE`: SIMULATION
- `DHT22_PIN`: 4
- `HX711_DAT_PIN`: 5, `HX711_CLK_PIN`: 6
- `ESP32_IP`: 192.168.1.100

## HAL Function Verification

- **Ping Check**: Verified. HAL successfully probes devices to check active sockets.
- **DHT22 Read**: Verified. Reads temperature and humidity from virtual environment.
- **HX711 Read**: Verified. Queries SQLite database and sums unit weights of products on selected rack.
- **GPIO Write**: Verified. Writes state to simulated register maps.
