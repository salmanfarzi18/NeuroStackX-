# Phase 15A - WebSocket Gateway Report

**Validated At:** 2026-07-05 14:01:04  
**WebSocket Gateway Status:** 🟢 **PASS**

## WebSocket Specifications

The WebSocket gateway (`backend/app/iot/websocket_gateway.py`) streams real-time events to the frontend.
- **Endpoint**: `/api/iot/ws` (FastAPI WebSocket router).
- **Connection manager**: Stores list of active `WebSocket` connections and handles connects/disconnects.
- **Thread-Safe Broadcasts**: Pushes events from background simulation threads using `asyncio.run_coroutine_threadsafe` to bridge sync to async contexts.
- **Ping/Pong Heartbeats**: Client connection health checks.

## Payload Layouts

- **SENSOR_READING**:
  `{"event_type": "SENSOR_READING", "payload": {"device_id": "DHT22-COLD-01", "sensor_type": "TEMPERATURE", "value": 4.25, "unit": "°C"}}`
- **ALERT**:
  `{"event_type": "ALERT", "payload": {"device_id": "LC-RACK-A1", "alert_type": "THRESHOLD_BREACH", "severity": "Warning", "description": "Rack overload detected..."}}`
- **RFID_SCAN**:
  `{"event_type": "RFID_SCAN", "payload": {"rfid_uid": "E2000001BF", "product_name": "Product A", "event_type": "ENTRY"}}`
