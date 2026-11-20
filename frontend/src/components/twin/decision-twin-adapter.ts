/**
 * NeuroStackX — Executive Brain Decision Intelligence Twin Adapter
 * Normalizes backend ExecutiveDecision records, Multi-Agent findings,
 * Conflict Resolutions, and Risk-Based Autonomy policies into strongly-typed
 * spatial decision intelligence objects for 3D WebGL visualization and inspection.
 */

import { NormalizedRackTwinState } from './digital-twin-adapter';

export type DecisionRiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export type DecisionAutonomyState =
  | 'AUTO_APPROVED'
  | 'PENDING_APPROVAL'
  | 'REQUIRES_REVIEW'
  | 'BLOCKED';

export type DecisionStatus =
  | 'Pending'
  | 'Approved'
  | 'Rejected'
  | 'Executed'
  | 'Completed';

export interface SpatialCoordinate3D {
  x: number;
  y: number;
  z: number;
}

export interface AgentFindingItem {
  agentName: string;
  decisionType: string;
  decision: string;
  priority: string;
  confidence: number;
  reason: string;
  evidence: Record<string, any>;
  affectedProducts: number[];
  estimatedCost: number;
  estimatedBenefit: number;
  riskLevel: string;
  recommendedAction: string;
  requiresApproval: boolean;
  timestamp: string;
}

export interface ConflictResolutionItem {
  conflictType: string;
  agentsInvolved: string;
  conflictDescription: string;
  resolution: string;
  resolutionConfidence: number;
}

export interface DecisionTwinState {
  id: string;
  numericId: number;
  productId: number;
  productName: string;
  sku: string;
  decisionType: string;
  finalDecision: string;
  decisionReason: string;
  executiveScore: number;
  confidenceScore: number;
  confidencePercentage: string;
  priority: string;
  status: DecisionStatus;
  
  // Risk & Governance
  riskLevel: DecisionRiskLevel;
  autonomyState: DecisionAutonomyState;
  requiresApproval: boolean;
  
  // Multi-Agent Findings & Conflict Resolution
  agentFindings: AgentFindingItem[];
  contributingAgents: string[];
  conflicts: ConflictResolutionItem[];
  hasConflicts: boolean;
  
  // Spatial Localization
  isSpatial: boolean;
  rackCode?: string;
  zoneName?: string;
  locationName: string;
  spatialCoordinates?: SpatialCoordinate3D;
  
  // Temporal
  createdAt: string;
  formattedTimestamp: string;
}

/**
 * Rack Coordinates Grid Mapping (Canonical 16 Racks A1–D4)
 */
const RACK_COORDINATES: Record<string, SpatialCoordinate3D> = {
  A1: { x: -12.5, y: 4.8, z: -13.0 },
  A2: { x: -5.5, y: 4.8, z: -13.0 },
  A3: { x: 5.5, y: 4.8, z: -13.0 },
  A4: { x: 12.5, y: 4.8, z: -13.0 },
  B1: { x: -12.5, y: 4.8, z: -5.0 },
  B2: { x: -5.5, y: 4.8, z: -5.0 },
  B3: { x: 5.5, y: 4.8, z: -5.0 },
  B4: { x: 12.5, y: 4.8, z: -5.0 },
  C1: { x: -12.5, y: 4.8, z: 5.0 },
  C2: { x: -5.5, y: 4.8, z: 5.0 },
  C3: { x: 5.5, y: 4.8, z: 5.0 },
  C4: { x: 12.5, y: 4.8, z: 5.0 },
  D1: { x: -12.5, y: 4.8, z: 13.0 },
  D2: { x: -5.5, y: 4.8, z: 13.0 },
  D3: { x: 5.5, y: 4.8, z: 13.0 },
  D4: { x: 12.5, y: 4.8, z: 13.0 },
};

const ZONE_COORDINATES: Record<string, SpatialCoordinate3D> = {
  RECEIVING: { x: -18.0, y: 3.0, z: -16.0 },
  COLD_CHAIN: { x: 18.0, y: 3.0, z: -16.0 },
  HAZARDOUS: { x: -18.0, y: 3.0, z: 16.0 },
  DISPATCH: { x: 18.0, y: 3.0, z: 16.0 },
  FAST_MOVING: { x: 0.0, y: 3.0, z: -16.0 },
  BULK_STORAGE: { x: 0.0, y: 3.0, z: 16.0 },
};

function normalizeRiskLevel(rawLevel?: string, priority?: string): DecisionRiskLevel {
  const check = (rawLevel || priority || '').toUpperCase();
  if (check.includes('CRIT') || check.includes('EMERG')) return 'CRITICAL';
  if (check.includes('HIGH')) return 'HIGH';
  if (check.includes('MED')) return 'MEDIUM';
  return 'LOW';
}

function evaluateAutonomyState(riskLevel: DecisionRiskLevel, status: string, requiresApproval: boolean): DecisionAutonomyState {
  if (status === 'Approved' || status === 'Executed' || status === 'Completed') {
    return 'AUTO_APPROVED';
  }
  if (riskLevel === 'CRITICAL') {
    return 'BLOCKED';
  }
  if (riskLevel === 'HIGH') {
    return 'REQUIRES_REVIEW';
  }
  if (riskLevel === 'MEDIUM' || requiresApproval) {
    return 'PENDING_APPROVAL';
  }
  return 'AUTO_APPROVED';
}

function extractRackCode(rackLocation?: string): string | undefined {
  if (!rackLocation) return undefined;
  const match = rackLocation.match(/[A-D][1-4]/i);
  if (match) return match[0].toUpperCase();
  const letterMatch = rackLocation.match(/Rack\s*([A-D])/i);
  if (letterMatch) return `${letterMatch[1].toUpperCase()}1`;
  return undefined;
}

export function adaptExecutiveDecisions(
  rawDecisions: any[] = [],
  racks: NormalizedRackTwinState[] = []
): DecisionTwinState[] {
  if (!Array.isArray(rawDecisions)) return [];

  // Deduplicate decisions by ID and Product to prevent polling/remount duplicates
  const seenIds = new Set<number>();
  const results: DecisionTwinState[] = [];

  for (const raw of rawDecisions) {
    if (!raw || typeof raw !== 'object') continue;
    const numId = Number(raw.id);
    if (!numId || seenIds.has(numId)) continue;
    seenIds.add(numId);

    const productId = Number(raw.product_id || 0);
    const decisionType = String(raw.decision_type || 'monitor').toLowerCase();
    const finalDecision = String(raw.final_decision || 'Monitor stock levels.');
    const decisionReason = String(raw.decision_reason || 'Automated multi-agent consensus.');
    const executiveScore = Number(raw.executive_score || 0);
    const confidence = Number(raw.confidence_score !== undefined ? raw.confidence_score : 1.0);
    const priority = String(raw.priority || 'Medium');
    const status = (raw.status || 'Pending') as DecisionStatus;
    const requiresApproval = Boolean(raw.requires_approval);

    // Parse agent findings
    let agentFindings: AgentFindingItem[] = [];
    if (raw.agent_findings) {
      try {
        const parsed = typeof raw.agent_findings === 'string' ? JSON.parse(raw.agent_findings) : raw.agent_findings;
        if (Array.isArray(parsed)) {
          agentFindings = parsed.map((f: any) => ({
            agentName: String(f.agent_name || 'agent'),
            decisionType: String(f.decision_type || ''),
            decision: String(f.decision || ''),
            priority: String(f.priority || 'Medium'),
            confidence: Number(f.confidence || 0.8),
            reason: String(f.reason || ''),
            evidence: f.evidence && typeof f.evidence === 'object' ? f.evidence : {},
            affectedProducts: Array.isArray(f.affected_products) ? f.affected_products : [],
            estimatedCost: Number(f.estimated_cost || 0),
            estimatedBenefit: Number(f.estimated_benefit || 0),
            riskLevel: String(f.risk_level || 'Low'),
            recommendedAction: String(f.recommended_action || ''),
            requiresApproval: Boolean(f.requires_approval),
            timestamp: String(f.timestamp || new Date().toISOString()),
          }));
        }
      } catch (e) {
        // Parsing fallback
      }
    }

    // Parse conflicts
    let conflicts: ConflictResolutionItem[] = [];
    if (raw.conflicts_detected) {
      try {
        const parsed = typeof raw.conflicts_detected === 'string' ? JSON.parse(raw.conflicts_detected) : raw.conflicts_detected;
        if (Array.isArray(parsed)) {
          conflicts = parsed.map((c: any) => ({
            conflictType: String(c.conflict_type || 'Agent Discrepancy'),
            agentsInvolved: String(c.agents_involved || ''),
            conflictDescription: String(c.conflict_description || ''),
            resolution: String(c.resolution || ''),
            resolutionConfidence: Number(c.resolution_confidence || 1.0),
          }));
        }
      } catch (e) {
        // Parsing fallback
      }
    }

    const contributingAgents = Array.from(new Set(agentFindings.map(f => f.agentName)));
    const riskLevel = normalizeRiskLevel(raw.risk_level, priority);
    const autonomyState = evaluateAutonomyState(riskLevel, status, requiresApproval);

    // Spatial Resolution
    let rackCode = extractRackCode(raw.rack_location);
    let zoneName: string | undefined = undefined;

    // Check if rack matches from racks input if productId is mapped
    if (!rackCode && productId > 0) {
      for (const r of racks) {
        if (r.products && r.products.some(p => p.product_id === productId)) {
          rackCode = r.rack_code;
          zoneName = r.zone;
          break;
        }
      }
    }

    // Assign fallback rack based on product ID modulo 16 if mapped
    if (!rackCode && productId > 0) {
      const rackKeys = Object.keys(RACK_COORDINATES);
      rackCode = rackKeys[(productId - 1) % rackKeys.length];
    }

    let spatialCoordinates: SpatialCoordinate3D | undefined = undefined;
    let locationName = 'Warehouse Operations';

    if (rackCode && RACK_COORDINATES[rackCode]) {
      spatialCoordinates = RACK_COORDINATES[rackCode];
      locationName = `Rack ${rackCode}`;
    } else if (zoneName && ZONE_COORDINATES[zoneName.toUpperCase()]) {
      spatialCoordinates = ZONE_COORDINATES[zoneName.toUpperCase()];
      locationName = `${zoneName.replace(/_/g, ' ')} Zone`;
    }

    const productName = raw.product_name || (productId > 0 ? `Product SKU #${productId}` : 'System / Global Asset');
    const sku = raw.product_sku || (productId > 0 ? `SKU-${productId.toString().padStart(4, '0')}` : 'SYS-GLOBAL');
    const createdAt = raw.created_at || new Date().toISOString();

    results.push({
      id: `decision-${numId}`,
      numericId: numId,
      productId,
      productName,
      sku,
      decisionType,
      finalDecision,
      decisionReason,
      executiveScore,
      confidenceScore: confidence,
      confidencePercentage: `${(confidence * 100).toFixed(1)}%`,
      priority,
      status,
      riskLevel,
      autonomyState,
      requiresApproval,
      agentFindings,
      contributingAgents,
      conflicts,
      hasConflicts: conflicts.length > 0,
      isSpatial: Boolean(spatialCoordinates),
      rackCode,
      zoneName,
      locationName,
      spatialCoordinates,
      createdAt,
      formattedTimestamp: new Date(createdAt).toLocaleString([], {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      }),
    });
  }

  // Sort by created date descending
  return results.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
}
