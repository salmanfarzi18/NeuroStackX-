export type Cell = [number, number];
export type Overlay = 'routes' | 'heat' | 'utilization' | 'bottlenecks';
export type Vehicle = {
  id: string; x: number; z: number; battery: number; route: Cell[]; charger: Cell;
  status: string; order: string | null; payload: number; steps: number; waits: number;
};
export type Zone = {
  id: string; name: string; x: number; z: number; w: number; d: number; colour: string;
  units: number; vehicles: number; blocked: number; capacity: number; utilization: number;
};
export type Rack = { id: string; zone: string; x: number; z: number; access: Cell; units: number };
export type Batch = { id: string; units: number; expiry: string | null; hold: boolean };
export type SKU = {
  sku: string; name: string; category: string; bin: string; zone: string;
  barcode: string; available: number; units: number; velocity: number; price: number; batches: Batch[];
};
export type Agent = {
  id: string; name: string; policy: string; threshold: number; min: number; max: number;
  unit: string; runs: number; confidence: number | null; status: string; last_action: string | null;
};
export type Decision = { tick: number; agent: string; text: string; severity: string };
export type Cycle = {
  id: string; sku: string; stage: number; status: string; order: string | null;
  events: {step: number; text: string; tick: number}[];
};
export type Order = {
  id: string; sku: string; status: string; priority: string; units: number;
  vehicle: string | null; label: string | null; duration_seconds?: number;
  on_time?: boolean; picked_from: {batch: string; units: number}[];
};
export type Intelligence = {
  temperature: number; cooling: boolean; vibration: number; pick_latency: number; source: string;
  anomaly: { flagged: boolean; score: number; calibration: string } | null;
};
export type WarehouseSnapshot = {
  mode: 'simulation'; version: number; tick: number; autopilot: boolean;
  manual_run: boolean; last_update: string;
  kpis: { orders: number; units: number; otif: number | null; utilization: number; active_agvs: number; cost_saved: number };
  warehouse: { width: number; depth: number; dock: Cell; packing: Cell; dispatch: Cell; chargers: Cell[] };
  agv_fleet: Vehicle[];
  catalog: SKU[];
  zones_heatmap: Zone[];
  racks: Rack[];
  agents: Agent[];
  decisions: Decision[];
  pipeline_state: Cycle[];
  intelligence_metrics: Intelligence;
  learning_loop: { samples: number; estimate: number | null; mae: number | null; last_outcome: string | null; stage: string };
  throughput: { tick: number; dispatched: number; units: number }[];
  inventory_health: { available: number; unavailable: number };
  orders: Order[];
  purchase_drafts: { sku: string; units: number; point: number; supplier: string | null }[];
  promotions: { sku: string; batch: string; expiry: string; units: number }[];
};

export type DemandResult = {
  sku: string; status: 'evaluated' | 'insufficient_history'; available: number; required_days?: number;
  history: { day: string; units: number }[];
  forecast?: { day: string; lstm: number; xgboost: number }[];
  metrics?: { lstm_mae: number; xgboost_mae: number; baseline_mae: number; holdout_days: number; training_days: number };
  reorder?: { lead_days: number; target: number; shortfall: number };
};

export type VisionResult = {
  weights: string; objects: { label: string; score: number; box: [number, number, number, number] }[];
  text: { text: string; score: number }[]; barcodes: string[]; label_dates: string[]; ocr_status: 'read' | 'unavailable';
};
