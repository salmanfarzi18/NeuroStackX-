# Phase 15A - IoT Simulation Engine Report

**Validated At:** 2026-07-05 14:01:04  
**Simulation Loop Verification:** 🟢 **PASS**

## Simulation Mechanics

The background simulation worker thread (`backend/app/iot/simulation_engine.py`):
- Runs a daemon thread loop checking for `SimulationSession` status.
- Applies a `frequency_multiplier` (1.0x to 10.0x) to throttle update frequencies.
- **Ambient Environment Simulation**: DHT22 readings fluctuate using a sinusoidal diurnal cycle matching hours of the day (e.g. peaking at 6 PM, cooling at 6 AM) with random noise.
- **Weight Drift Simulation**: HX711 load cells calculate cumulative weight from the database plus a tare weight.
- **Random RFID scans**: ENTRY and EXIT scan events occur randomly.
- **Camera audits**: Shelf audits check visible quantities and report mismatches.
- **Battery & Signal Drift**: Simulates slow battery drain (-0.05% per step) and WiFi RSSI fluctuations.

## State Management

- **Start/Pause/Stop**: Verified. Database flag controls thread loop execution.
- **Speed multiplier**: Tested. Frequencies increase correctly under higher multipliers.
