# Phase 15A - IoT Device Registry Report

**Validated At:** 2026-07-05 14:01:04  
**Bootstrap Registry Status:** 🟢 **PASS**

## Bootstrapped Devices List

The device registry (`backend/app/iot/device_registry.py`) populates the following default IoT fleet:

1. **GATEWAY-01**: Raspberry Pi Central Gateway (Zone: Central Server Room)
2. **DHT22-COLD-01**: Cold Storage Temperature/Humidity Sensor (Zone: Cold Storage Zone)
3. **DHT22-GEN-01**: General Warehouse Temperature/Humidity Sensor (Zone: General Zone)
4. **CAM-RACK-A1**: ESP32-CAM Rack A1 Shelf Camera (Zone: General Zone, Rack: RACK-A1)
5. **CAM-RACK-B2**: ESP32-CAM Rack B2 Shelf Camera (Zone: Cold Storage Zone, Rack: RACK-B2)
6. **LC-RACK-A1**: HX711 Load Cell Rack A1 Weigh-Scale (Zone: General Zone, Rack: RACK-A1)
7. **LC-RACK-B2**: HX711 Load Cell Rack B2 Weigh-Scale (Zone: Cold Storage Zone, Rack: RACK-B2)
8. **RFID-ENTRY-01**: RFID Entrance Gate Reader (Zone: Dock Entry Zone)
9. **RFID-EXIT-01**: RFID Exit Gate Reader (Zone: Dock Exit Zone)
10. **ESP32-CTRL-01**: General ESP32 Pin Controller (Zone: General Zone)

## Verification Checks

- **Bootstrapping**: PASS. 10 devices registered with MAC/IP mappings.
- **MAC Uniqueness**: Checked. Database raises integrity constraints on duplicate MAC addresses.
- **Activity Tracker**: PASS. heartbeat dates are updated on communication.
