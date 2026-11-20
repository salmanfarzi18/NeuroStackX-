/**
 * NeuroStackX — Digital Twin Data Adapter Layer
 * Normalizes backend API payloads and maps business metrics to 3D spatial state.
 * Isolates Three.js rendering engine from raw backend schema changes.
 */

import { RackStatus, RackTwinItem, RackStoredProduct } from './twin-types';

export interface NormalizedBatchState {
  id?: number;
  batchNumber: string;
  batch_number: string;
  expiryDate?: string;
  expiry_date?: string;
  daysRemaining?: number;
  status?: string;
}

export interface NormalizedProductState {
  id: number;
  productId: number;
  product_id: number;
  productName: string;
  sku: string;
  quantity: number;
  category?: string;
  product: {
    id: number;
    name: string;
    sku: string;
    category?: string;
  };
  batch: NormalizedBatchState | null;
}

export interface NormalizedExpiryRiskState {
  productName: string;
  batchNumber: string;
  daysRemaining: number;
  riskLevel: 'INFO' | 'WARNING' | 'CRITICAL';
}

export interface NormalizedRackTwinState extends RackTwinItem {
  id: number;
  rackCode: string; // "A1" .. "D4"
  rack_code: string;
  rackName: string;
  rack_name: string;
  zone: string; // "FAST_MOVING", "EXPIRY", etc.
  capacity: number;
  currentUtilization: number;
  current_utilization: number;
  utilizationPercentage: number;
  utilization_percentage: number;
  healthScore: number;
  status: RackStatus | string;
  occupancySlots: number; // 0 to 6 visual pallet slots
  isOverloaded: boolean;
  products: NormalizedProductState[];
  expiryRisks: NormalizedExpiryRiskState[];
  expiry_risks?: any[];
  hasData: boolean;
}

export interface NormalizedZoneTwinState {
  id: number;
  zoneName: string;
  zoneType: string;
  capacity: number;
  utilization: number;
  utilizationPercentage: number;
  healthScore: number;
  isCongested: boolean;
}

export interface NormalizedWarehouseTwinState {
  overallHealth: number;
  inventoryAccuracy: number;
  efficiency: number;
  averageRackUtilization: number;
  averageZoneUtilization: number;
  totalProductsMapped: number;
  totalActiveEvents: number;
  racks: NormalizedRackTwinState[];
  zones: NormalizedZoneTwinState[];
  lastSynchronizedAt: string;
}

// Canonical physical 16-rack positions in the warehouse
export const CANONICAL_RACK_CODES = [
  'A1', 'A2', 'A3', 'A4',
  'B1', 'B2', 'B3', 'B4',
  'C1', 'C2', 'C3', 'C4',
  'D1', 'D2', 'D3', 'D4'
] as const;

/**
 * Deterministic mapping from utilization percentage to physical shelf/pallet occupancy.
 * A rack has 3 vertical tiers, each supporting 2 pallet bays (Total: 6 slots).
 */
export function calculateOccupancySlots(utilizationPercentage: number): { slots: number; isOverloaded: boolean } {
  if (isNaN(utilizationPercentage) || utilizationPercentage <= 0) {
    return { slots: 0, isOverloaded: false };
  }
  if (utilizationPercentage > 100) {
    return { slots: 6, isOverloaded: true };
  }
  if (utilizationPercentage <= 16) {
    return { slots: 1, isOverloaded: false };
  }
  if (utilizationPercentage <= 33) {
    return { slots: 2, isOverloaded: false };
  }
  if (utilizationPercentage <= 50) {
    return { slots: 3, isOverloaded: false };
  }
  if (utilizationPercentage <= 66) {
    return { slots: 4, isOverloaded: false };
  }
  if (utilizationPercentage <= 85) {
    return { slots: 5, isOverloaded: false };
  }
  return { slots: 6, isOverloaded: false };
}

/**
 * Normalizes backend rack status string into strongly-typed RackStatus.
 */
export function normalizeRackStatus(rawStatus?: string, utilizationPercentage: number = 0): RackStatus | string {
  if (!rawStatus) {
    if (utilizationPercentage > 100) return 'OVERLOADED';
    if (utilizationPercentage > 85) return 'CRITICAL';
    if (utilizationPercentage > 70) return 'WARNING';
    if (utilizationPercentage > 0) return 'HEALTHY';
    return 'LOW UTILIZATION';
  }

  const upper = rawStatus.trim().toUpperCase();
  if (upper === 'OVERLOADED') return 'OVERLOADED';
  if (upper === 'CRITICAL') return 'CRITICAL';
  if (upper === 'WARNING') return 'WARNING';
  if (upper === 'HEALTHY') return 'HEALTHY';
  if (upper === 'LOW UTILIZATION' || upper === 'LOW_UTILIZATION') return 'LOW UTILIZATION';
  if (upper === 'UNKNOWN' || upper === 'NO DATA') return 'UNKNOWN';
  return upper;
}

/**
 * Pure adapter converting raw backend digital twin dashboard response into
 * verified, normalized frontend twin state.
 *
 * Guarantees that:
 * 1. Missing backend racks are represented as UNKNOWN with hasData: false (no fake data).
 * 2. Visual slots are deterministically computed (0 to 6).
 * 3. Status strings are canonicalized.
 * 4. Product and batch arrays are fully sanitized.
 */
export function adaptDigitalTwinDashboard(raw: any): NormalizedWarehouseTwinState {
  const healthObj = raw?.health || {};
  const rawRacks: any[] = Array.isArray(raw?.racks) ? raw.racks : [];
  const rawZones: any[] = Array.isArray(raw?.zones) ? raw.zones : [];

  // Map of received racks by uppercase rack_code
  const receivedRacksMap = new Map<string, any>();
  rawRacks.forEach((r: any) => {
    if (r?.rack_code) {
      receivedRacksMap.set(String(r.rack_code).trim().toUpperCase(), r);
    }
  });

  // Build normalized list for all 16 canonical racks
  const racks: NormalizedRackTwinState[] = CANONICAL_RACK_CODES.map((code) => {
    const r = receivedRacksMap.get(code);

    if (!r) {
      // Backend does not have data for this physical position: DO NOT fabricate state
      return {
        id: 0,
        rackCode: code,
        rack_code: code,
        rackName: `Rack ${code}`,
        rack_name: `Rack ${code}`,
        zone: 'UNKNOWN',
        capacity: 0,
        currentUtilization: 0,
        current_utilization: 0,
        utilizationPercentage: 0,
        utilization_percentage: 0,
        healthScore: 0,
        status: 'UNKNOWN',
        occupancySlots: 0,
        isOverloaded: false,
        products: [],
        expiryRisks: [],
        expiry_risks: [],
        hasData: false,
      };
    }

    const capacity = Number(r?.capacity) || 100;
    const currentUtilization = Number(r?.current_utilization) || 0;
    const utilizationPercentage = typeof r?.utilization_percentage === 'number'
      ? Number(r.utilization_percentage.toFixed(1))
      : capacity > 0
      ? Number(((currentUtilization / capacity) * 100).toFixed(1))
      : 0;

    const { slots, isOverloaded } = calculateOccupancySlots(utilizationPercentage);
    const status = normalizeRackStatus(r?.status, utilizationPercentage);

    // Normalize mapped products
    const products: NormalizedProductState[] = Array.isArray(r?.products)
      ? r.products.map((pItem: any) => {
          const prodId = Number(pItem?.product_id) || Number(pItem?.product?.id) || 0;
          const prodName = pItem?.product?.name || `Product #${prodId || pItem?.id || ''}`;
          const prodSku = pItem?.product?.sku || 'N/A';
          const prodCategory = pItem?.product?.category;
          const batchObj = pItem?.batch
            ? {
                id: pItem.batch.id,
                batchNumber: pItem.batch.batch_number || 'N/A',
                batch_number: pItem.batch.batch_number || 'N/A',
                expiryDate: pItem.batch.expiry_date,
                expiry_date: pItem.batch.expiry_date,
              }
            : null;

          return {
            id: Number(pItem?.id) || 0,
            productId: prodId,
            product_id: prodId,
            productName: prodName,
            sku: prodSku,
            quantity: Number(pItem?.quantity) || 0,
            category: prodCategory,
            product: {
              id: prodId,
              name: prodName,
              sku: prodSku,
              category: prodCategory,
            },
            batch: batchObj,
          };
        })
      : [];

    // Normalize expiry risks
    const expiryRisks: NormalizedExpiryRiskState[] = Array.isArray(r?.expiry_risks)
      ? r.expiry_risks.map((exp: any) => ({
          productName: exp?.product_name || 'Item',
          batchNumber: exp?.batch_number || 'N/A',
          daysRemaining: Number(exp?.days_remaining) || 0,
          riskLevel: (exp?.risk_level as any) || 'WARNING',
        }))
      : [];

    return {
      id: Number(r?.id) || 0,
      rackCode: code,
      rack_code: code,
      rackName: String(r?.rack_name || `Rack ${code}`),
      rack_name: String(r?.rack_name || `Rack ${code}`),
      zone: String(r?.zone || 'FAST_MOVING').toUpperCase(),
      capacity,
      currentUtilization,
      current_utilization: currentUtilization,
      utilizationPercentage,
      utilization_percentage: utilizationPercentage,
      healthScore: Number(r?.health_score) || 100.0,
      status,
      occupancySlots: slots,
      isOverloaded: isOverloaded || status === 'OVERLOADED',
      products,
      expiryRisks,
      expiry_risks: r?.expiry_risks || [],
      hasData: true,
    };
  });

  // Adapt Zones
  const zones: NormalizedZoneTwinState[] = rawZones.map((z: any) => {
    const capacity = Number(z?.capacity) || 1000;
    const utilization = Number(z?.utilization) || 0;
    const utilizationPercentage = typeof z?.utilization_percentage === 'number'
      ? Number(z.utilization_percentage.toFixed(1))
      : capacity > 0
      ? Number(((utilization / capacity) * 100).toFixed(1))
      : 0;

    return {
      id: Number(z?.id) || 0,
      zoneName: String(z?.zone_name || ''),
      zoneType: String(z?.zone_type || '').toUpperCase(),
      capacity,
      utilization,
      utilizationPercentage,
      healthScore: Number(z?.health_score) || 100.0,
      isCongested: utilizationPercentage >= 85,
    };
  });

  return {
    overallHealth: Number(healthObj?.overall_score) || 100.0,
    inventoryAccuracy: Number(healthObj?.inventory_accuracy) || 100.0,
    efficiency: Number(raw?.efficiency) || 100.0,
    averageRackUtilization: Number(healthObj?.rack_utilization) || 0.0,
    averageZoneUtilization: Number(healthObj?.zone_utilization) || 0.0,
    totalProductsMapped: Number(healthObj?.total_products_mapped) || 0,
    totalActiveEvents: Number(healthObj?.total_active_events) || 0,
    racks,
    zones,
    lastSynchronizedAt: new Date().toISOString(),
  };
}
