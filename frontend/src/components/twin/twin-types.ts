/**
 * NeuroStackX — 3D Warehouse Digital Twin Type Definitions
 * Spatially structured, typed contracts for Three.js engine and React UI.
 */

export type RackStatus = 'HEALTHY' | 'WARNING' | 'CRITICAL' | 'OVERLOADED' | 'LOW UTILIZATION';

export type ZoneType = 
  | 'FAST_MOVING' 
  | 'SLOW_MOVING' 
  | 'EXPIRY' 
  | 'PROMOTION' 
  | 'RECEIVING' 
  | 'DISPATCH';

export interface RackStoredProduct {
  id: number;
  product_id: number;
  quantity: number;
  product?: {
    id: number;
    name: string;
    sku: string;
    category?: string;
  };
  batch?: {
    id?: number;
    batch_number: string;
    expiry_date?: string;
  } | null;
}

export interface RackTwinItem {
  id: number;
  rack_code: string; // "A1" .. "D4"
  rack_name?: string;
  zone: string;
  capacity: number;
  current_utilization: number;
  utilization_percentage: number;
  status: RackStatus | string;
  occupancySlots?: number; // 0 to 6 visual pallet bays occupied
  isOverloaded?: boolean;
  products?: RackStoredProduct[];
  expiry_risks?: any[];
  last_audited?: string;
  temperature_c?: number;
  humidity_pct?: number;
  hasData?: boolean;
}

export interface ZoneTwinItem {
  id: number;
  name: string;
  code: string;
  utilization: number;
  capacity?: number;
  rack_count?: number;
  active_skus?: number;
  color?: string;
}

import type { AITwinFinding } from './ai-twin-adapter';
import type { DecisionTwinState } from './decision-twin-adapter';

export type CameraViewMode = 'isometric' | 'top' | 'focused';

export interface Warehouse3DHandle {
  zoomIn: () => void;
  zoomOut: () => void;
  resetView: () => void;
  setViewMode: (mode: CameraViewMode) => void;
  focusRack: (rackCode: string) => void;
  focusDevice: (deviceId: string) => void;
  focusFinding: (findingId: string) => void;
  focusDecision: (decisionId: string) => void;
  triggerRfidMovementAnimation: (
    source: string | [number, number, number],
    target: string | [number, number, number],
    isAuthorized: boolean
  ) => void;
}

export interface Warehouse3DCanvasProps {
  racks?: RackTwinItem[];
  selectedRackCode?: string | null;
  onSelectRack?: (rackCode: string | null) => void;
  devices?: import('./iot-twin-adapter').IoTDeviceTwinState[];
  selectedDeviceId?: string | null;
  onSelectDevice?: (deviceId: string | null) => void;
  aiFindings?: AITwinFinding[];
  selectedFindingId?: string | null;
  onSelectFinding?: (findingId: string | null) => void;
  decisions?: DecisionTwinState[];
  selectedDecisionId?: string | null;
  onSelectDecision?: (decisionId: string | null) => void;
  showDevices?: boolean;
  showRfidGates?: boolean;
  showAiLayer?: boolean;
  showDecisionLayer?: boolean;
  viewMode?: CameraViewMode;
  onViewModeChange?: (mode: CameraViewMode) => void;
  className?: string;
}

export interface RackInspectorProps {
  rack: RackTwinItem | null;
  aiFindings?: AITwinFinding[];
  decisions?: DecisionTwinState[];
  onClose: () => void;
  onFocusRack?: (rackCode: string) => void;
  onSelectFinding?: (finding: AITwinFinding) => void;
  onSelectDecision?: (decision: DecisionTwinState) => void;
  className?: string;
}

export interface TwinViewControlsProps {
  currentView: CameraViewMode;
  onSetView: (mode: CameraViewMode) => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onReset: () => void;
  className?: string;
}

export interface RackSpatialLayout {
  code: string;
  row: string; // 'A' | 'B' | 'C' | 'D'
  col: number; // 1 | 2 | 3 | 4
  x: number;
  y: number;
  z: number;
  zone: ZoneType;
  defaultStatus: RackStatus;
}

