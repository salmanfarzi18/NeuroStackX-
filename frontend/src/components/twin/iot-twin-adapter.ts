/**
 * NeuroStackX — IoT & RFID Digital Twin Data Adapter Layer
 * Normalizes backend IoT devices, telemetry streams, alerts, and RFID movement events
 * and computes deterministic 3D spatial anchor coordinates for the Three.js warehouse.
 */

export interface TelemetryReadingState {
  temperature?: number;
  humidity?: number;
  weight?: number;
  rawUnit?: string;
  lastReadingTime?: string;
  timestamp?: string;
  source?: string;
}

export interface DeviceSpatialCoordinates {
  x: number;
  y: number;
  z: number;
}

export type IoTDeviceType =
  | 'DHT22'
  | 'LOAD_CELL'
  | 'RFID_READER'
  | 'ESP32_CAM'
  | 'CAMERA'
  | 'ESP32'
  | 'RASPI'
  | 'GATEWAY'
  | 'OTHER';

export type DeviceOperationalStatus =
  | 'Online'
  | 'Offline'
  | 'Warning'
  | 'Critical'
  | 'Unknown'
  | 'ONLINE'
  | 'OFFLINE'
  | 'WARNING'
  | 'CRITICAL';

export interface DeviceAlertState {
  alertId: number | string;
  deviceId: string;
  severity: string;
  message: string;
  metricName?: string;
  createdAt: string;
}

export interface IoTDeviceTwinState {
  id: number;
  deviceId: string;
  deviceName: string;
  name: string; // alias
  deviceType: IoTDeviceType;
  type: IoTDeviceType; // alias
  mode: string;
  status: DeviceOperationalStatus;
  warehouseZone: string | null;
  zone: string; // alias
  rackCode: string | null;
  batteryLevel: number;
  signalStrength: number;
  lastCommunication: string | null;
  lastSeen?: string; // alias
  ipAddress: string;
  macAddress: string;
  firmwareVersion?: string;
  uptime: number;
  uptimeSeconds?: number; // alias
  telemetry: TelemetryReadingState;
  latestTelemetry: TelemetryReadingState | null; // alias
  hasActiveAlert: boolean;
  hasAlert: boolean; // alias
  activeAlertSeverity?: 'INFO' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' | 'WARNING' | null;
  alertSeverity?: 'CRITICAL' | 'WARNING' | null; // alias
  activeAlertMessage?: string;
  activeAlerts: DeviceAlertState[];
  spatialLocation: DeviceSpatialCoordinates | null;
  position3D: [number, number, number];
  isSpatial: boolean;
}

export interface RFIDEventTwinState {
  id?: number | string;
  eventId: string;
  rfidUid?: string;
  tagUid: string;
  deviceId?: string;
  readerId: string;
  eventType?: 'ENTRY' | 'EXIT' | 'TAG_DETECTED' | 'TAG_MOVED' | 'TAG_LOST' | 'TAG_REAPPEARED';
  rackCode?: string | null;
  zoneId?: string | null;
  productId?: number | null;
  productName?: string;
  source?: string;
  previousLocation?: string;
  newLocation: string;
  signalStrength?: number | null;
  confidence?: number | null;
  isAuthorized: boolean;
  authorizationReason?: string;
  anomalyDetected?: boolean;
  createdAt?: string;
  timestamp: string;
  sourceCoords?: [number, number, number];
  targetCoords?: [number, number, number];
}

// 3D Warehouse spatial coordinate reference maps
export const ROW_Z_MAP: Record<string, number> = {
  A: -13.0,
  B: -5.0,
  C: 5.0,
  D: 13.0,
};

export const COL_X_MAP: Record<number, number> = {
  1: -12.5,
  2: -5.5,
  3: 5.5,
  4: 12.5,
};

/**
 * Extracts canonical rack code (e.g. "RACK-A1" -> "A1")
 */
export function sanitizeRackCode(rawCode?: string | null): string | null {
  if (!rawCode) return null;
  const match = rawCode.match(/([A-D][1-4])/i);
  return match ? match[1].toUpperCase() : null;
}

/**
 * Calculates 3D coordinates for any rack A1–D4
 */
export function calculateRackCoordinates(rackCode: string): [number, number, number] {
  const code = sanitizeRackCode(rackCode);
  if (!code) return [0, 2.5, 0];
  const row = code[0];
  const col = parseInt(code[1], 10);
  const x = COL_X_MAP[col] ?? 0;
  const z = ROW_Z_MAP[row] ?? 0;
  return [x, 2.4, z];
}

/**
 * Computes deterministic 3D spatial anchor for an IoT device
 */
export function computeDeviceSpatialCoordinates(
  rawDevice: any,
  deviceType: IoTDeviceType
): DeviceSpatialCoordinates | null {
  const rackCode = sanitizeRackCode(rawDevice.rack_code);
  const zone = (rawDevice.warehouse_zone || '').trim().toLowerCase();

  // 1. Rack-anchored devices
  if (rackCode) {
    const row = rackCode[0];
    const col = parseInt(rackCode[1], 10);
    const rackX = COL_X_MAP[col];
    const rackZ = ROW_Z_MAP[row];

    if (rackX !== undefined && rackZ !== undefined) {
      if (deviceType === 'LOAD_CELL') {
        // Load cell sensor plate mounted at base of rack upright
        return { x: rackX - 2.2, y: 0.15, z: rackZ + 1.2 };
      }
      if (deviceType === 'ESP32_CAM' || deviceType === 'CAMERA') {
        // Inspection camera mounted on top crossbeam of rack
        return { x: rackX, y: 5.8, z: rackZ + 1.25 };
      }
      // General rack sensor
      return { x: rackX + 2.2, y: 3.2, z: rackZ };
    }
  }

  // 2. Zone-anchored devices (Fixed infrastructure)
  if (rawDevice.device_id === 'RFID-ENTRY-01' || zone.includes('dock entry') || zone.includes('receiving')) {
    // Dock Bay entrance gate portal
    return { x: -11.0, y: 1.6, z: -20.5 };
  }

  if (rawDevice.device_id === 'RFID-EXIT-01' || zone.includes('dock exit') || zone.includes('dispatch')) {
    // Dock Bay exit gate portal
    return { x: 11.0, y: 1.6, z: -20.5 };
  }

  if (rawDevice.device_id === 'DHT22-COLD-01' || zone.includes('cold storage')) {
    // High-level environmental sensor mounted above Cold Storage Row B
    return { x: -9.0, y: 5.8, z: -5.0 };
  }

  if (rawDevice.device_id === 'DHT22-GEN-01' || zone.includes('general zone')) {
    // High-level environmental sensor mounted above General Storage Row A
    return { x: -9.0, y: 5.8, z: -13.0 };
  }

  if (rawDevice.device_id === 'DHT-TEST-1' || rawDevice.device_id === 'RFID-TEST-1' || zone.includes('zone a')) {
    const isRfid = rawDevice.device_id.includes('RFID');
    return { x: 9.0, y: isRfid ? 1.6 : 5.8, z: -13.0 };
  }

  if (rawDevice.device_id === 'GATEWAY-01' || zone.includes('server') || zone.includes('central')) {
    // Server / Gateway position
    return { x: -21.0, y: 1.8, z: -21.0 };
  }

  if (rawDevice.device_id === 'ESP32-CTRL-01') {
    // Central zone controller
    return { x: 0.0, y: 3.8, z: -13.0 };
  }

  // Unmapped device without physical anchor
  return null;
}

/**
 * Normalizes raw device type string
 */
export function normalizeDeviceType(rawType?: string): IoTDeviceType {
  const t = (rawType || '').toUpperCase().trim();
  if (t === 'DHT22') return 'DHT22';
  if (t === 'LOAD_CELL' || t === 'HX711' || t === 'WEIGHT') return 'LOAD_CELL';
  if (t === 'RFID_READER' || t === 'RC522' || t === 'RFID') return 'RFID_READER';
  if (t === 'ESP32_CAM' || t === 'CAMERA') return 'CAMERA';
  if (t === 'ESP32') return 'ESP32';
  if (t === 'RASPI' || t === 'GATEWAY') return 'GATEWAY';
  return 'OTHER';
}

/**
 * Normalizes device operational status
 */
export function normalizeDeviceStatus(rawStatus?: string, hasCriticalAlert?: boolean): DeviceOperationalStatus {
  if (hasCriticalAlert) return 'CRITICAL';
  const s = (rawStatus || '').toUpperCase().trim();
  if (s === 'ONLINE') return 'ONLINE';
  if (s === 'OFFLINE') return 'OFFLINE';
  if (s === 'WARNING') return 'WARNING';
  if (s === 'CRITICAL') return 'CRITICAL';
  return 'ONLINE';
}

/**
 * Adapts raw IoT device list and telemetry readings into strongly-typed twin states
 */
export function adaptIoTDevices(
  rawDevices: any[] = [],
  rawTelemetry: any[] = [],
  rawAlerts: any[] = []
): IoTDeviceTwinState[] {
  // 1. Group telemetry by device_id
  const telemetryByDevice = new Map<string, TelemetryReadingState>();

  for (const reading of rawTelemetry) {
    const devId = reading.device_id;
    if (!devId) continue;

    const existing = telemetryByDevice.get(devId) || {};
    const type = (reading.sensor_type || reading.metric_name || '').toUpperCase();
    const val = typeof reading.value === 'string' ? parseFloat(reading.value) : (reading.value ?? reading.numeric_value);

    if (val !== undefined && val !== null && !isNaN(val)) {
      if ((type === 'TEMPERATURE' || type === 'TEMP') && existing.temperature === undefined) {
        existing.temperature = Math.round(val * 100) / 100;
      } else if ((type === 'HUMIDITY' || type === 'HUM') && existing.humidity === undefined) {
        existing.humidity = Math.round(val * 100) / 100;
      } else if ((type === 'WEIGHT' || type === 'LOAD') && existing.weight === undefined) {
        existing.weight = Math.round(val * 100) / 100;
      }
    }

    if (!existing.lastReadingTime && (reading.created_at || reading.timestamp)) {
      existing.lastReadingTime = reading.created_at || reading.timestamp;
      existing.timestamp = existing.lastReadingTime;
      existing.source = reading.source;
    }
    existing.rawUnit = reading.unit || existing.rawUnit;

    telemetryByDevice.set(devId, existing);
  }

  // 2. Group active alerts by device_id
  const alertsByDevice = new Map<string, DeviceAlertState[]>();
  for (const alert of rawAlerts) {
    if (!alert.resolved && alert.device_id) {
      const list = alertsByDevice.get(alert.device_id) || [];
      list.push({
        alertId: alert.id ?? Date.now(),
        deviceId: alert.device_id,
        severity: alert.severity || 'WARNING',
        message: alert.message || alert.description || 'Hardware alert triggered',
        metricName: alert.metric_name || 'telemetry',
        createdAt: alert.created_at || new Date().toISOString(),
      });
      alertsByDevice.set(alert.device_id, list);
    }
  }

  // 3. Normalize each device
  return rawDevices.map((d) => {
    const devType = normalizeDeviceType(d.device_type);
    const devAlerts = alertsByDevice.get(d.device_id) || [];
    const hasAlert = devAlerts.length > 0;
    const isCritical = devAlerts.some((a) => a.severity === 'CRITICAL');
    const status = normalizeDeviceStatus(d.status, isCritical);
    const telemetry = telemetryByDevice.get(d.device_id) || {};
    const hasTelemetryValues =
      telemetry.temperature !== undefined ||
      telemetry.humidity !== undefined ||
      telemetry.weight !== undefined;
    const latestTelemetry = hasTelemetryValues ? telemetry : null;
    const spatialLocation = computeDeviceSpatialCoordinates(d, devType);
    const position3D: [number, number, number] = spatialLocation
      ? [spatialLocation.x, spatialLocation.y, spatialLocation.z]
      : [0, 0, 0];

    return {
      id: d.id,
      deviceId: d.device_id,
      deviceName: d.device_name || d.device_id,
      name: d.device_name || d.device_id,
      deviceType: devType,
      type: devType,
      mode: d.mode || 'REAL',
      status,
      warehouseZone: d.warehouse_zone || null,
      zone: d.warehouse_zone ? d.warehouse_zone.replace(/_/g, ' ') : 'General Area',
      rackCode: sanitizeRackCode(d.rack_code),
      batteryLevel: d.battery_level ?? 100,
      signalStrength: d.signal_strength ?? -50,
      lastCommunication: d.last_communication || d.last_heartbeat || null,
      lastSeen: d.last_communication || d.last_heartbeat || undefined,
      ipAddress: d.ip_address || '192.168.1.100',
      macAddress: d.mac_address || 'N/A',
      firmwareVersion: d.firmware_version || 'v2.4.1-prod',
      uptime: d.uptime ?? 3600,
      uptimeSeconds: d.uptime ?? 3600,
      telemetry,
      latestTelemetry,
      hasActiveAlert: hasAlert,
      hasAlert,
      activeAlertSeverity: isCritical ? 'CRITICAL' : hasAlert ? 'WARNING' : null,
      alertSeverity: isCritical ? 'CRITICAL' : hasAlert ? 'WARNING' : null,
      activeAlertMessage: devAlerts[0]?.message,
      activeAlerts: devAlerts,
      spatialLocation,
      position3D,
      isSpatial: spatialLocation !== null,
    };
  });
}

/**
 * Extracts and constructs an RFIDEventTwinState from raw telemetry reading
 */
export function buildRFIDEventFromTelemetry(telemetry: any): RFIDEventTwinState | null {
  if (!telemetry) return null;
  const isRfid =
    telemetry.device_id?.includes('RFID') ||
    telemetry.sensor_type?.includes('RFID') ||
    telemetry.metric_name?.includes('rfid');

  if (!isRfid) return null;

  const rawData = telemetry.data || telemetry.payload || {};
  const isAuth = telemetry.is_authorized ?? rawData.is_authorized ?? true;
  const isExit = telemetry.device_id?.includes('EXIT');

  const sourceCoords: [number, number, number] = isExit ? [5.5, 2.4, 5.0] : [-11.0, 1.6, -20.5];
  const targetCoords: [number, number, number] = isExit ? [11.0, 1.6, -20.5] : [5.5, 2.4, -5.0];

  return {
    id: telemetry.id || `rfid-${Date.now()}`,
    eventId: `rfid-${telemetry.id || Date.now()}`,
    rfidUid: telemetry.tag_uid || rawData.tag_uid || 'TAG-RFID-GEN',
    tagUid: telemetry.tag_uid || rawData.tag_uid || 'TAG-RFID-GEN',
    deviceId: telemetry.device_id || 'RFID-READER',
    readerId: telemetry.device_id || 'RFID-READER',
    eventType: isExit ? 'EXIT' : 'ENTRY',
    rackCode: telemetry.rack_code || null,
    zoneId: telemetry.zone_id || null,
    productId: telemetry.product_id || rawData.product_id,
    productName: telemetry.product_name || rawData.product_name || 'Standard Warehouse Asset',
    previousLocation: isExit ? 'Rack C3' : 'Receiving Bay',
    newLocation: isExit ? 'Dispatch Bay' : 'Rack B3',
    isAuthorized: isAuth,
    authorizationReason: isAuth
      ? 'Validated against approved warehouse dispatch schedule'
      : 'UNAUTHORIZED: No dispatch manifest registered for this tag',
    anomalyDetected: !isAuth,
    createdAt: telemetry.created_at || telemetry.timestamp || new Date().toISOString(),
    timestamp: telemetry.created_at || telemetry.timestamp || new Date().toISOString(),
    sourceCoords,
    targetCoords,
  };
}
