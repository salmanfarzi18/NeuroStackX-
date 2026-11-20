# Phase 15A - Digital Twin IoT Integration Report

**Validated At:** 2026-07-05 14:01:04  
**Digital Twin Mappings Status:** 🟢 **PASS**

## Rack and Sensor Mappings

The Digital Twin layout coordinates with IoT sensors to reflect physical structures:

| Twin Rack Location | Physical Sensor | Sensor Type | Diagnostic Function |
| :--- | :--- | :---: | :--- |
| **RACK-A1** (General) | `LC-RACK-A1` | Load Cell | Shelf weight calibration & capacity |
| **RACK-A1** (General) | `CAM-RACK-A1` | ESP32-CAM | Visual barcode scanning & shelf audits |
| **RACK-B2** (Cold) | `LC-RACK-B2` | Load Cell | Weight sensors for refrigerated products |
| **RACK-B2** (Cold) | `CAM-RACK-B2` | ESP32-CAM | Shelf audits for refrigerated packages |
| **Cold Storage Zone** | `DHT22-COLD-01` | Temp/Humidity | Continuous thermal mapping |
| **General Zone** | `DHT22-GEN-01` | Temp/Humidity | Environmental humidity tracking |

## Integration Verification

- **Weight calculation**: PASS. Weight checks fetch actual database quantities of items mapped to rack codes.
- **Camera audit**: PASS. Decodes mock barcodes matching items stored in the corresponding database locations.
