# Step 10: IoT Audit Report
**NeuroStackX (NSX) Platform Health Audit**

## 1. Simulator Hardware Telemetry
- Simulates 10 IoT devices across sensors and actuators:
  - **DHT22**: Temperature ( Bangalore/Chennai Cold Chain) and Humidity.
  - **HX711**: Load cell weight sensors for racks.
  - **RC522**: Virtual RFID scanners recording gateway entries/exits.
  - **ESP32-CAM**: Virtual camera scan trigger.

## 2. Heartbeat Watchdog & Alerts
- Watchdog successfully detects inactive gateways and transitions them to `OFFLINE`.
- Incidents are published to the event bus, triggering Risk Agent re-evaluation.

## 3. WebSocket Gateway & Replay
- WebSocket connection relays sensor packets correctly.
- Replay engine logs and plays back sensor telemetry at configurable multiplier speeds (up to 3x).
