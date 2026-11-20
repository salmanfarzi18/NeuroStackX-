import * as THREE from 'three';
import { RackStatus } from './twin-types';

/**
 * Shared material manager for 3D Warehouse Twin.
 * Avoids recreation of materials on every frame to ensure 60fps performance and zero memory leaks.
 */
export class TwinMaterialsManager {
  // Floor and Environment Materials
  readonly floorMaterial: THREE.MeshStandardMaterial;
  readonly aisleMarkingMaterial: THREE.MeshBasicMaterial;
  readonly dockStagingMaterial: THREE.MeshBasicMaterial;
  readonly dockHazardMaterial: THREE.MeshBasicMaterial;
  readonly wallMaterial: THREE.MeshStandardMaterial;
  
  // Rack Structural Materials
  readonly uprightMaterial: THREE.MeshStandardMaterial;
  readonly shelfBeamMaterial: THREE.MeshStandardMaterial;
  readonly palletMaterial: THREE.MeshStandardMaterial;
  readonly cartonMaterialA: THREE.MeshStandardMaterial;
  readonly cartonMaterialB: THREE.MeshStandardMaterial;

  // Status Materials (Subtle accents, strictly enterprise light theme)
  readonly statusHealthy: THREE.MeshStandardMaterial;
  readonly statusWarning: THREE.MeshStandardMaterial;
  readonly statusCritical: THREE.MeshStandardMaterial;
  readonly statusOverloaded: THREE.MeshStandardMaterial;
  readonly statusLowUtil: THREE.MeshStandardMaterial;
  readonly statusUnknown: THREE.MeshStandardMaterial;

  // Interaction State Materials
  readonly hoverMaterial: THREE.MeshStandardMaterial;
  readonly selectedMaterial: THREE.MeshStandardMaterial;

  // IoT & RFID Structural and Status Materials
  readonly deviceCasingMaterial: THREE.MeshStandardMaterial;
  readonly deviceAccentMaterial: THREE.MeshStandardMaterial;
  readonly loadCellMaterial: THREE.MeshStandardMaterial;
  readonly rfidGateMaterial: THREE.MeshStandardMaterial;
  readonly deviceOnlineMaterial: THREE.MeshStandardMaterial;
  readonly deviceOfflineMaterial: THREE.MeshStandardMaterial;
  readonly deviceWarningMaterial: THREE.MeshStandardMaterial;
  readonly deviceCriticalMaterial: THREE.MeshStandardMaterial;
  readonly rfidAuthorizedLineMaterial: THREE.LineBasicMaterial;
  readonly rfidUnauthorizedLineMaterial: THREE.LineBasicMaterial;

  // AI/ML & Computer Vision Spatial Intelligence Materials
  readonly aiBeaconPurple: THREE.MeshStandardMaterial;
  readonly aiBeaconCritical: THREE.MeshStandardMaterial;
  readonly aiBeaconWarning: THREE.MeshStandardMaterial;
  readonly aiBeaconInfo: THREE.MeshStandardMaterial;
  readonly aiBeaconHealthy: THREE.MeshStandardMaterial;

  constructor() {
    // Floor: Premium light concrete / industrial coated epoxy
    this.floorMaterial = new THREE.MeshStandardMaterial({
      color: 0xf8fafc,
      roughness: 0.85,
      metalness: 0.05,
    });

    // Floor Markings: Clean pedestrian and forklift safety boundary
    this.aisleMarkingMaterial = new THREE.MeshBasicMaterial({
      color: 0x94a3b8,
      transparent: true,
      opacity: 0.45,
    });

    // Loading Dock Staging Area Pad
    this.dockStagingMaterial = new THREE.MeshBasicMaterial({
      color: 0x3b82f6,
      transparent: true,
      opacity: 0.12,
    });

    // Hazard Stripes Material (Dock loading door boundary)
    this.dockHazardMaterial = new THREE.MeshBasicMaterial({
      color: 0xf59e0b,
      transparent: true,
      opacity: 0.35,
    });

    // Subtle Warehouse Boundary Perimeter Walls
    this.wallMaterial = new THREE.MeshStandardMaterial({
      color: 0xe2e8f0,
      roughness: 0.9,
      metalness: 0.02,
      transparent: true,
      opacity: 0.6,
    });

    // Uprights: Industrial structural steel in soft neutral gray
    this.uprightMaterial = new THREE.MeshStandardMaterial({
      color: 0x64748b,
      roughness: 0.5,
      metalness: 0.35,
    });

    // Shelves / Horizontal Load Beams: Clean light alloy
    this.shelfBeamMaterial = new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      roughness: 0.6,
      metalness: 0.2,
    });

    // Pallet Base (light natural pine wood / composite deck)
    this.palletMaterial = new THREE.MeshStandardMaterial({
      color: 0xd6c29b,
      roughness: 0.9,
      metalness: 0.0,
    });

    // Storage Cartons / Totes (Neutral cardboard & industrial blue tote)
    this.cartonMaterialA = new THREE.MeshStandardMaterial({
      color: 0xc4b59d, // Cardboard Kraft
      roughness: 0.85,
      metalness: 0.0,
    });

    this.cartonMaterialB = new THREE.MeshStandardMaterial({
      color: 0xa5b4fc, // Soft indigo tote
      roughness: 0.7,
      metalness: 0.1,
    });

    // Status Accents
    this.statusHealthy = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      roughness: 0.4,
      metalness: 0.2,
      emissive: 0x059669,
      emissiveIntensity: 0.15,
    });

    this.statusWarning = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.4,
      metalness: 0.2,
      emissive: 0xd97706,
      emissiveIntensity: 0.2,
    });

    this.statusCritical = new THREE.MeshStandardMaterial({
      color: 0xef4444,
      roughness: 0.4,
      metalness: 0.2,
      emissive: 0xdc2626,
      emissiveIntensity: 0.25,
    });

    this.statusOverloaded = new THREE.MeshStandardMaterial({
      color: 0xb91c1c,
      roughness: 0.3,
      metalness: 0.3,
      emissive: 0x991b1b,
      emissiveIntensity: 0.35,
    });

    this.statusLowUtil = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      roughness: 0.4,
      metalness: 0.2,
      emissive: 0x0284c7,
      emissiveIntensity: 0.15,
    });

    this.statusUnknown = new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      roughness: 0.6,
      metalness: 0.1,
      emissive: 0x64748b,
      emissiveIntensity: 0.1,
    });

    // Hover Highlight Material (Soft Violet Outline)
    this.hoverMaterial = new THREE.MeshStandardMaterial({
      color: 0x8b5cf6,
      roughness: 0.3,
      metalness: 0.2,
      emissive: 0x7c3aed,
      emissiveIntensity: 0.35,
    });

    // Selected Material (Vibrant NeuroStackX Purple)
    this.selectedMaterial = new THREE.MeshStandardMaterial({
      color: 0x6c4cf6,
      roughness: 0.25,
      metalness: 0.3,
      emissive: 0x5b3de2,
      emissiveIntensity: 0.5,
    });

    // IoT & RFID Materials
    this.deviceCasingMaterial = new THREE.MeshStandardMaterial({
      color: 0xf8fafc,
      roughness: 0.3,
      metalness: 0.2,
    });

    this.deviceAccentMaterial = new THREE.MeshStandardMaterial({
      color: 0x0284c7, // Clean cyan accent
      roughness: 0.4,
      metalness: 0.2,
    });

    this.loadCellMaterial = new THREE.MeshStandardMaterial({
      color: 0x334155, // Dark load plate
      roughness: 0.5,
      metalness: 0.6,
    });

    this.rfidGateMaterial = new THREE.MeshStandardMaterial({
      color: 0x4f46e5, // Indigo RFID gate arch
      roughness: 0.35,
      metalness: 0.3,
    });

    this.deviceOnlineMaterial = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0x10b981,
      emissiveIntensity: 0.6,
    });

    this.deviceOfflineMaterial = new THREE.MeshStandardMaterial({
      color: 0x64748b,
      roughness: 0.7,
      metalness: 0.1,
    });

    this.deviceWarningMaterial = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0xf59e0b,
      emissiveIntensity: 0.7,
    });

    this.deviceCriticalMaterial = new THREE.MeshStandardMaterial({
      color: 0xef4444,
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0xef4444,
      emissiveIntensity: 0.9,
    });

    this.rfidAuthorizedLineMaterial = new THREE.LineBasicMaterial({
      color: 0x10b981,
      linewidth: 3,
      transparent: true,
      opacity: 0.85,
    });

    this.rfidUnauthorizedLineMaterial = new THREE.LineBasicMaterial({
      color: 0xef4444,
      linewidth: 3,
      transparent: true,
      opacity: 0.9,
    });

    // AI/ML & Computer Vision Spatial Intelligence Materials
    this.aiBeaconPurple = new THREE.MeshStandardMaterial({
      color: 0x6c4cf6, // Primary AI Purple
      roughness: 0.2,
      metalness: 0.3,
      emissive: 0x6c4cf6,
      emissiveIntensity: 0.75,
    });

    this.aiBeaconCritical = new THREE.MeshStandardMaterial({
      color: 0xef4444, // Critical Risk / Stockout Red
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0xef4444,
      emissiveIntensity: 0.9,
    });

    this.aiBeaconWarning = new THREE.MeshStandardMaterial({
      color: 0xf59e0b, // Expiry / Warning Amber
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0xf59e0b,
      emissiveIntensity: 0.7,
    });

    this.aiBeaconInfo = new THREE.MeshStandardMaterial({
      color: 0x3b82f6, // Informational / Vision Blue
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0x3b82f6,
      emissiveIntensity: 0.65,
    });

    this.aiBeaconHealthy = new THREE.MeshStandardMaterial({
      color: 0x10b981, // High Growth / Velocity Green
      roughness: 0.2,
      metalness: 0.2,
      emissive: 0x10b981,
      emissiveIntensity: 0.65,
    });

    // Executive Decision Diamond Materials (Multi-Agent Brain Spatial Nodes)
    this.decisionDiamondPurple = new THREE.MeshStandardMaterial({
      color: 0x8b5cf6, // Executive Violet
      roughness: 0.15,
      metalness: 0.4,
      emissive: 0x7c3aed,
      emissiveIntensity: 0.85,
    });

    this.decisionDiamondCritical = new THREE.MeshStandardMaterial({
      color: 0xef4444, // High/Critical Risk Red
      roughness: 0.15,
      metalness: 0.4,
      emissive: 0xdc2626,
      emissiveIntensity: 0.95,
    });

    this.decisionDiamondWarning = new THREE.MeshStandardMaterial({
      color: 0xf59e0b, // Medium Risk Amber
      roughness: 0.15,
      metalness: 0.3,
      emissive: 0xd97706,
      emissiveIntensity: 0.8,
    });

    this.decisionDiamondApproved = new THREE.MeshStandardMaterial({
      color: 0x10b981, // Auto-Approved / Executed Emerald
      roughness: 0.2,
      metalness: 0.3,
      emissive: 0x059669,
      emissiveIntensity: 0.7,
    });

    this.decisionDiamondBlue = new THREE.MeshStandardMaterial({
      color: 0x3b82f6, // Procurement / Rebalance Cyan-Blue
      roughness: 0.2,
      metalness: 0.3,
      emissive: 0x2563eb,
      emissiveIntensity: 0.7,
    });
  }

  // Executive Decision Diamond Materials
  readonly decisionDiamondPurple: THREE.MeshStandardMaterial;
  readonly decisionDiamondCritical: THREE.MeshStandardMaterial;
  readonly decisionDiamondWarning: THREE.MeshStandardMaterial;
  readonly decisionDiamondApproved: THREE.MeshStandardMaterial;
  readonly decisionDiamondBlue: THREE.MeshStandardMaterial;

  /**
   * Get matching material for an Executive Decision diamond mesh
   */
  getDecisionMaterial(riskLevel?: string, status?: string, decisionType?: string): THREE.MeshStandardMaterial {
    if (status?.toUpperCase() === 'APPROVED' || status?.toUpperCase() === 'EXECUTED') {
      return this.decisionDiamondApproved;
    }
    if (riskLevel?.toUpperCase() === 'CRITICAL' || riskLevel?.toUpperCase() === 'HIGH') {
      return this.decisionDiamondCritical;
    }
    if (riskLevel?.toUpperCase() === 'MEDIUM') {
      return this.decisionDiamondWarning;
    }
    if (decisionType?.toUpperCase().includes('PROCURE') || decisionType?.toUpperCase().includes('REBALANCE')) {
      return this.decisionDiamondBlue;
    }
    return this.decisionDiamondPurple;
  }

  /**
   * Get matching status material for an IoT device based on operational state and active alerts
   */
  getDeviceStatusMaterial(status?: string, hasAlert: boolean = false, alertSeverity?: string | null): THREE.MeshStandardMaterial {
    if (hasAlert || alertSeverity === 'CRITICAL' || status?.toLowerCase() === 'critical') {
      return this.deviceCriticalMaterial;
    }
    if (alertSeverity === 'WARNING' || alertSeverity === 'HIGH' || alertSeverity === 'MEDIUM' || status?.toLowerCase() === 'warning') {
      return this.deviceWarningMaterial;
    }
    if (status?.toLowerCase() === 'offline') {
      return this.deviceOfflineMaterial;
    }
    return this.deviceOnlineMaterial;
  }

  /**
   * Get matching material for an AI spatial finding indicator
   */
  getAIFindingMaterial(severity?: string, type?: string): THREE.MeshStandardMaterial {
    if (severity === 'CRITICAL' || type === 'STOCKOUT_RISK') {
      return this.aiBeaconCritical;
    }
    if (severity === 'WARNING' || type === 'EXPIRY_RISK' || type === 'SLOW_MOVING') {
      return this.aiBeaconWarning;
    }
    if (severity === 'HEALTHY' || type === 'FAST_MOVING') {
      return this.aiBeaconHealthy;
    }
    if (type === 'VISION_DETECTION' || type === 'VISION_AUDIT') {
      return this.aiBeaconInfo;
    }
    return this.aiBeaconPurple;
  }

  /**
   * Get the matching status accent material for a rack status string
   */
  getStatusMaterial(status: RackStatus | string): THREE.MeshStandardMaterial {
    switch (status?.toUpperCase()) {
      case 'OVERLOADED':
        return this.statusOverloaded;
      case 'CRITICAL':
        return this.statusCritical;
      case 'WARNING':
        return this.statusWarning;
      case 'LOW UTILIZATION':
      case 'LOW_UTILIZATION':
        return this.statusLowUtil;
      case 'UNKNOWN':
      case 'NO DATA':
      case 'NO_DATA':
        return this.statusUnknown;
      case 'HEALTHY':
      default:
        return this.statusHealthy;
    }
  }

  /**
   * Dispose all created materials to prevent GPU leaks on component unmount
   */
  dispose(): void {
    this.floorMaterial.dispose();
    this.aisleMarkingMaterial.dispose();
    this.dockStagingMaterial.dispose();
    this.dockHazardMaterial.dispose();
    this.wallMaterial.dispose();
    this.uprightMaterial.dispose();
    this.shelfBeamMaterial.dispose();
    this.palletMaterial.dispose();
    this.cartonMaterialA.dispose();
    this.cartonMaterialB.dispose();
    this.statusHealthy.dispose();
    this.statusWarning.dispose();
    this.statusCritical.dispose();
    this.statusOverloaded.dispose();
    this.statusLowUtil.dispose();
    this.statusUnknown.dispose();
    this.hoverMaterial.dispose();
    this.selectedMaterial.dispose();
    this.deviceCasingMaterial.dispose();
    this.deviceAccentMaterial.dispose();
    this.loadCellMaterial.dispose();
    this.rfidGateMaterial.dispose();
    this.deviceOnlineMaterial.dispose();
    this.deviceOfflineMaterial.dispose();
    this.deviceWarningMaterial.dispose();
    this.deviceCriticalMaterial.dispose();
    this.rfidAuthorizedLineMaterial.dispose();
    this.rfidUnauthorizedLineMaterial.dispose();
    this.aiBeaconPurple.dispose();
    this.aiBeaconCritical.dispose();
    this.aiBeaconWarning.dispose();
    this.aiBeaconInfo.dispose();
    this.aiBeaconHealthy.dispose();
    this.decisionDiamondPurple.dispose();
    this.decisionDiamondCritical.dispose();
    this.decisionDiamondWarning.dispose();
    this.decisionDiamondApproved.dispose();
    this.decisionDiamondBlue.dispose();
  }
}
