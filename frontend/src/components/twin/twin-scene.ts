import * as THREE from 'three';
import { RackTwinItem, RackStatus } from './twin-types';
import { TwinMaterialsManager } from './twin-materials';
import { calculateOccupancySlots } from './digital-twin-adapter';

export interface RackMeshNode {
  code: string;
  rackId: number;
  group: THREE.Group;
  hitBox: THREE.Mesh;
  statusMesh: THREE.Mesh;
  labelSprite: THREE.Sprite;
  palletBays: THREE.Group[]; // 6 slots: Tier 1 (L, R), Tier 2 (L, R), Tier 3 (L, R)
  overflowGroup: THREE.Group; // Stacked overflow cluster for >100% capacity
  currentStatus: string;
  isSelected: boolean;
  isHovered: boolean;
}

export interface DeviceMeshNode {
  deviceId: string;
  deviceType: string;
  group: THREE.Group;
  hitBox: THREE.Mesh;
  indicatorMesh: THREE.Mesh;
  labelSprite?: THREE.Sprite;
  currentStatus: string;
  hasAlert: boolean;
  isSelected: boolean;
  isHovered: boolean;
}

export interface AIFindingMeshNode {
  findingId: string;
  type: string;
  severity: string;
  group: THREE.Group;
  hitBox: THREE.Mesh;
  beaconMesh: THREE.Mesh;
  pulseRing: THREE.Mesh;
  labelSprite?: THREE.Sprite;
  rackCode?: string;
  isSelected: boolean;
  isHovered: boolean;
}

export interface DecisionMeshNode {
  decisionId: string;
  decisionType: string;
  riskLevel: string;
  group: THREE.Group;
  hitBox: THREE.Mesh;
  diamondMesh: THREE.Mesh;
  haloRing: THREE.Mesh;
  labelSprite?: THREE.Sprite;
  targetRack?: string;
  targetZone?: string;
  isSelected: boolean;
  isHovered: boolean;
}

export interface TwinSceneContext {
  scene: THREE.Scene;
  materials: TwinMaterialsManager;
  rackNodes: Map<string, RackMeshNode>;
  deviceNodes: Map<string, DeviceMeshNode>;
  aiNodes: Map<string, AIFindingMeshNode>;
  decisionNodes: Map<string, DecisionMeshNode>;
  interactiveMeshes: THREE.Mesh[]; // hitboxes for raycaster (racks, devices, AI findings & executive decisions)
  triggerRfidMovement: (
    source: string | [number, number, number],
    target: string | [number, number, number],
    isAuthorized: boolean
  ) => void;
  dispose: () => void;
}

/**
 * Creates a dynamic canvas texture for rack labels (e.g. "A1", "B3").
 * Rendered crisply with high contrast on light theme.
 */
function createRackLabelTexture(text: string, subtext?: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    // Soft glass badge background with subtle border
    ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
    ctx.beginPath();
    ctx.roundRect(10, 10, 236, 108, 16);
    ctx.fill();

    ctx.strokeStyle = '#cbd5e1';
    ctx.lineWidth = 4;
    ctx.stroke();

    // Text: Rack Code
    ctx.fillStyle = '#0f172a';
    ctx.font = 'bold 54px monospace, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 128, subtext ? 54 : 64);

    if (subtext) {
      ctx.fillStyle = '#64748b';
      ctx.font = 'bold 22px sans-serif';
      ctx.fillText(subtext, 128, 92);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  return texture;
}

/**
 * Creates a floor zone marker texture with subtle typography
 */
function createZoneFloorTexture(zoneTitle: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, 512, 128);
    ctx.fillStyle = 'rgba(100, 116, 139, 0.35)';
    ctx.font = 'bold 36px monospace, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(zoneTitle, 256, 64);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  return texture;
}

/**
 * Builds the physical 3D storage rack assembly with uprights, crossbeams, pallets, and stock items.
 */
function buildRackMesh(
  code: string,
  rackId: number,
  materials: TwinMaterialsManager,
  disposables: { geometries: THREE.BufferGeometry[]; textures: THREE.Texture[] }
): RackMeshNode {
  const group = new THREE.Group();
  group.name = `Rack_${code}`;

  const width = 6.2;
  const depth = 2.4;
  const height = 4.8;

  // 1. Vertical Uprights (4 corner columns)
  const postGeom = new THREE.BoxGeometry(0.14, height, 0.14);
  disposables.geometries.push(postGeom);

  const halfW = width / 2 - 0.1;
  const halfD = depth / 2 - 0.1;
  const halfH = height / 2;

  const postPositions = [
    [-halfW, halfH, -halfD],
    [halfW, halfH, -halfD],
    [-halfW, halfH, halfD],
    [halfW, halfH, halfD],
  ];

  postPositions.forEach(([px, py, pz]) => {
    const post = new THREE.Mesh(postGeom, materials.uprightMaterial);
    post.position.set(px, py, pz);
    post.castShadow = true;
    post.receiveShadow = true;
    group.add(post);
  });

  // 2. Horizontal Shelf Beams (3 tiers)
  const beamGeomX = new THREE.BoxGeometry(width, 0.12, 0.1);
  const beamGeomZ = new THREE.BoxGeometry(0.1, 0.12, depth);
  disposables.geometries.push(beamGeomX, beamGeomZ);

  const shelfLevels = [1.2, 2.6, 4.0];

  // Pallet & Carton Geometries
  const palletGeom = new THREE.BoxGeometry(2.4, 0.16, 1.8);
  const cartonGeomA = new THREE.BoxGeometry(0.9, 0.7, 0.75);
  const cartonGeomB = new THREE.BoxGeometry(0.8, 0.6, 0.7);
  disposables.geometries.push(palletGeom, cartonGeomA, cartonGeomB);

  const palletBays: THREE.Group[] = [];

  shelfLevels.forEach((sy, tierIdx) => {
    // Front & Back Beams
    const fBeam = new THREE.Mesh(beamGeomX, materials.shelfBeamMaterial);
    fBeam.position.set(0, sy, halfD);
    group.add(fBeam);

    const bBeam = new THREE.Mesh(beamGeomX, materials.shelfBeamMaterial);
    bBeam.position.set(0, sy, -halfD);
    group.add(bBeam);

    // Side Crossbeams
    const lBeam = new THREE.Mesh(beamGeomZ, materials.shelfBeamMaterial);
    lBeam.position.set(-halfW, sy, 0);
    group.add(lBeam);

    const rBeam = new THREE.Mesh(beamGeomZ, materials.shelfBeamMaterial);
    rBeam.position.set(halfW, sy, 0);
    group.add(rBeam);

    // Left Pallet Position (Slot 0, 2, 4)
    const leftBay = new THREE.Group();
    leftBay.position.set(-1.45, sy, 0);
    const leftPallet = new THREE.Mesh(palletGeom, materials.palletMaterial);
    leftPallet.position.set(0, 0.1, 0);
    leftPallet.castShadow = true;
    leftBay.add(leftPallet);
    const c1 = new THREE.Mesh(cartonGeomA, tierIdx % 2 === 0 ? materials.cartonMaterialA : materials.cartonMaterialB);
    c1.position.set(0, 0.52, 0);
    c1.castShadow = true;
    leftBay.add(c1);
    group.add(leftBay);
    palletBays.push(leftBay);

    // Right Pallet Position (Slot 1, 3, 5)
    const rightBay = new THREE.Group();
    rightBay.position.set(1.45, sy, 0);
    const rightPallet = new THREE.Mesh(palletGeom, materials.palletMaterial);
    rightPallet.position.set(0, 0.1, 0);
    rightPallet.castShadow = true;
    rightBay.add(rightPallet);
    const c2 = new THREE.Mesh(cartonGeomB, materials.cartonMaterialA);
    c2.position.set(0, 0.48, 0);
    c2.castShadow = true;
    rightBay.add(c2);
    group.add(rightBay);
    palletBays.push(rightBay);
  });

  // Overflow cluster on top for overloaded racks (>100% capacity)
  const overflowGroup = new THREE.Group();
  overflowGroup.position.set(0, height + 0.1, 0);
  const overflowBoxA = new THREE.Mesh(cartonGeomA, materials.statusOverloaded);
  overflowBoxA.position.set(-0.8, 0.35, 0);
  overflowBoxA.castShadow = true;
  overflowGroup.add(overflowBoxA);
  const overflowBoxB = new THREE.Mesh(cartonGeomB, materials.statusOverloaded);
  overflowBoxB.position.set(0.8, 0.3, 0);
  overflowBoxB.castShadow = true;
  overflowGroup.add(overflowBoxB);
  overflowGroup.visible = false;
  group.add(overflowGroup);

  // 3. Status Accent Footing Bar (Visual health state indicator)
  const statusGeom = new THREE.BoxGeometry(width + 0.2, 0.18, 0.18);
  disposables.geometries.push(statusGeom);
  const statusMesh = new THREE.Mesh(statusGeom, materials.statusHealthy);
  statusMesh.position.set(0, 0.1, halfD + 0.05);
  group.add(statusMesh);

  // 4. Rack Label Billboard (Crisp overhead tag: "A1", "B3", etc.)
  const labelTex = createRackLabelTexture(code);
  disposables.textures.push(labelTex);
  const labelMat = new THREE.SpriteMaterial({ map: labelTex, transparent: true });
  const labelSprite = new THREE.Sprite(labelMat);
  labelSprite.scale.set(2.8, 1.4, 1);
  labelSprite.position.set(0, height + 1.0, 0);
  group.add(labelSprite);

  // 5. Hitbox for Raycasting (Bounding volume)
  const hitGeom = new THREE.BoxGeometry(width + 0.6, height + 1.6, depth + 0.6);
  disposables.geometries.push(hitGeom);
  const hitMat = new THREE.MeshBasicMaterial({ visible: false }); // Invisible target
  const hitBox = new THREE.Mesh(hitGeom, hitMat);
  hitBox.position.set(0, height / 2 + 0.5, 0);
  hitBox.userData = { rackCode: code, rackId };
  group.add(hitBox);

  return {
    code,
    rackId,
    group,
    hitBox,
    statusMesh,
    labelSprite,
    palletBays,
    overflowGroup,
    currentStatus: 'HEALTHY',
    isSelected: false,
    isHovered: false,
  };
}

/**
 * Creates a dynamic texture for IoT device floating labels (e.g. "DHT22-COLD-01", "2.7°C")
 */
function createDeviceLabelTexture(title: string, subtext?: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 96;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
    ctx.beginPath();
    ctx.roundRect(8, 8, 240, 80, 14);
    ctx.fill();

    ctx.strokeStyle = '#0284c7';
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.fillStyle = '#0f172a';
    ctx.font = 'bold 26px monospace, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(title, 128, subtext ? 36 : 48);

    if (subtext) {
      ctx.fillStyle = '#0369a1';
      ctx.font = 'bold 20px sans-serif';
      ctx.fillText(subtext, 128, 66);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  return texture;
}

/**
 * Builds a lightweight 3D IoT device marker based on hardware type
 */
export function buildDeviceMesh(
  device: import('./iot-twin-adapter').IoTDeviceTwinState,
  materials: TwinMaterialsManager,
  disposables: { geometries: THREE.BufferGeometry[]; textures: THREE.Texture[] }
): DeviceMeshNode {
  const group = new THREE.Group();
  group.name = `Device_${device.deviceId}`;

  let indicatorMesh: THREE.Mesh;
  let hitBox: THREE.Mesh;

  const statusMat = materials.getDeviceStatusMaterial(
    device.status,
    device.hasActiveAlert,
    device.activeAlertSeverity
  );

  if (device.deviceType === 'DHT22') {
    // Wall/Rack climate sensor pod
    const bodyGeom = new THREE.BoxGeometry(0.7, 0.9, 0.35);
    disposables.geometries.push(bodyGeom);
    const bodyMesh = new THREE.Mesh(bodyGeom, materials.deviceCasingMaterial);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Front vent face
    const faceGeom = new THREE.PlaneGeometry(0.55, 0.7);
    disposables.geometries.push(faceGeom);
    const faceMesh = new THREE.Mesh(faceGeom, materials.deviceAccentMaterial);
    faceMesh.position.z = 0.18;
    group.add(faceMesh);

    // Status indicator LED
    const ledGeom = new THREE.SphereGeometry(0.1, 16, 16);
    disposables.geometries.push(ledGeom);
    indicatorMesh = new THREE.Mesh(ledGeom, statusMat);
    indicatorMesh.position.set(0, 0.32, 0.2);
    group.add(indicatorMesh);

    // Hitbox for raycasting
    const hitGeom = new THREE.BoxGeometry(1.6, 1.6, 1.6);
    disposables.geometries.push(hitGeom);
    hitBox = new THREE.Mesh(hitGeom, new THREE.MeshBasicMaterial({ visible: false }));
    hitBox.userData = { type: 'device', deviceId: device.deviceId };
    group.add(hitBox);
  } else if (device.deviceType === 'LOAD_CELL') {
    // Low profile weighing load plate at rack foot
    const plateGeom = new THREE.BoxGeometry(1.4, 0.14, 1.4);
    disposables.geometries.push(plateGeom);
    const plateMesh = new THREE.Mesh(plateGeom, materials.loadCellMaterial);
    plateMesh.castShadow = true;
    plateMesh.receiveShadow = true;
    group.add(plateMesh);

    // Status rim / LED
    const ledGeom = new THREE.CylinderGeometry(0.12, 0.12, 0.16, 16);
    disposables.geometries.push(ledGeom);
    indicatorMesh = new THREE.Mesh(ledGeom, statusMat);
    indicatorMesh.position.set(0.5, 0.1, 0.5);
    group.add(indicatorMesh);

    const hitGeom = new THREE.BoxGeometry(1.8, 1.2, 1.8);
    disposables.geometries.push(hitGeom);
    hitBox = new THREE.Mesh(hitGeom, new THREE.MeshBasicMaterial({ visible: false }));
    hitBox.userData = { type: 'device', deviceId: device.deviceId };
    group.add(hitBox);
  } else if (device.deviceType === 'RFID_READER') {
    // Portal Arch for Docks
    const pylonGeom = new THREE.BoxGeometry(0.25, 3.2, 0.3);
    disposables.geometries.push(pylonGeom);

    const pylonLeft = new THREE.Mesh(pylonGeom, materials.rfidGateMaterial);
    pylonLeft.position.set(-1.8, 1.6, 0);
    pylonLeft.castShadow = true;
    group.add(pylonLeft);

    const pylonRight = new THREE.Mesh(pylonGeom, materials.rfidGateMaterial);
    pylonRight.position.set(1.8, 1.6, 0);
    pylonRight.castShadow = true;
    group.add(pylonRight);

    const beamGeom = new THREE.BoxGeometry(3.85, 0.3, 0.3);
    disposables.geometries.push(beamGeom);
    const beam = new THREE.Mesh(beamGeom, materials.rfidGateMaterial);
    beam.position.set(0, 3.1, 0);
    beam.castShadow = true;
    group.add(beam);

    // RFID Sensor Beacon in center
    const beaconGeom = new THREE.CylinderGeometry(0.24, 0.24, 0.18, 24);
    disposables.geometries.push(beaconGeom);
    indicatorMesh = new THREE.Mesh(beaconGeom, statusMat);
    indicatorMesh.position.set(0, 2.9, 0);
    group.add(indicatorMesh);

    const hitGeom = new THREE.BoxGeometry(4.2, 3.4, 1.4);
    disposables.geometries.push(hitGeom);
    hitBox = new THREE.Mesh(hitGeom, new THREE.MeshBasicMaterial({ visible: false }));
    hitBox.userData = { type: 'device', deviceId: device.deviceId };
    group.add(hitBox);
  } else if (device.deviceType === 'ESP32_CAM') {
    // Overhead camera unit
    const bracketGeom = new THREE.CylinderGeometry(0.08, 0.08, 0.35, 12);
    disposables.geometries.push(bracketGeom);
    const bracket = new THREE.Mesh(bracketGeom, materials.shelfBeamMaterial);
    bracket.position.set(0, 0.15, 0);
    group.add(bracket);

    const camGeom = new THREE.BoxGeometry(0.5, 0.35, 0.6);
    disposables.geometries.push(camGeom);
    const camBody = new THREE.Mesh(camGeom, materials.deviceCasingMaterial);
    camBody.rotation.x = Math.PI / 6; // Angled down 30 deg
    group.add(camBody);

    const ledGeom = new THREE.SphereGeometry(0.09, 12, 12);
    disposables.geometries.push(ledGeom);
    indicatorMesh = new THREE.Mesh(ledGeom, statusMat);
    indicatorMesh.position.set(0, 0.15, 0.3);
    group.add(indicatorMesh);

    const hitGeom = new THREE.BoxGeometry(1.4, 1.4, 1.4);
    disposables.geometries.push(hitGeom);
    hitBox = new THREE.Mesh(hitGeom, new THREE.MeshBasicMaterial({ visible: false }));
    hitBox.userData = { type: 'device', deviceId: device.deviceId };
    group.add(hitBox);
  } else {
    // Generic micro-controller enclosure (ESP32, Raspberry Pi)
    const boxGeom = new THREE.BoxGeometry(0.75, 0.6, 0.4);
    disposables.geometries.push(boxGeom);
    const boxMesh = new THREE.Mesh(boxGeom, materials.deviceCasingMaterial);
    boxMesh.castShadow = true;
    group.add(boxMesh);

    const ledGeom = new THREE.SphereGeometry(0.1, 16, 16);
    disposables.geometries.push(ledGeom);
    indicatorMesh = new THREE.Mesh(ledGeom, statusMat);
    indicatorMesh.position.set(0.22, 0.18, 0.22);
    group.add(indicatorMesh);

    const hitGeom = new THREE.BoxGeometry(1.4, 1.4, 1.4);
    disposables.geometries.push(hitGeom);
    hitBox = new THREE.Mesh(hitGeom, new THREE.MeshBasicMaterial({ visible: false }));
    hitBox.userData = { type: 'device', deviceId: device.deviceId };
    group.add(hitBox);
  }

  // Floating Label Sprite
  let subtext: string | undefined = undefined;
  if (device.telemetry?.temperature !== undefined) {
    subtext = `${device.telemetry.temperature}°C`;
  } else if (device.telemetry?.weight !== undefined) {
    subtext = `${device.telemetry.weight}kg`;
  } else {
    subtext = device.status;
  }

  const labelTex = createDeviceLabelTexture(device.deviceId, subtext);
  disposables.textures.push(labelTex);
  const labelMat = new THREE.SpriteMaterial({ map: labelTex, transparent: true, depthTest: false });
  const labelSprite = new THREE.Sprite(labelMat);
  const labelYOffset = device.deviceType === 'RFID_READER' ? 3.8 : device.deviceType === 'LOAD_CELL' ? 0.9 : 1.1;
  labelSprite.position.set(0, labelYOffset, 0);
  labelSprite.scale.set(3.2, 1.2, 1);
  group.add(labelSprite);

  return {
    deviceId: device.deviceId,
    deviceType: device.deviceType,
    group,
    hitBox,
    indicatorMesh,
    labelSprite,
    currentStatus: device.status,
    hasAlert: device.hasActiveAlert,
    isSelected: false,
    isHovered: false,
  };
}

/**
 * Creates a parabolic 3D movement arc representing an RFID inventory relocation event
 */
export function createRfidMovementArc(
  scene: THREE.Scene,
  materials: TwinMaterialsManager,
  sourcePos: THREE.Vector3,
  targetPos: THREE.Vector3,
  isAuthorized: boolean
): () => void {
  const midPoint = new THREE.Vector3()
    .addVectors(sourcePos, targetPos)
    .multiplyScalar(0.5);
  midPoint.y = Math.max(sourcePos.y, targetPos.y) + 4.5; // Arc apex

  const curve = new THREE.QuadraticBezierCurve3(sourcePos, midPoint, targetPos);
  const points = curve.getPoints(40);
  const geom = new THREE.BufferGeometry().setFromPoints(points);
  const mat = isAuthorized
    ? materials.rfidAuthorizedLineMaterial
    : materials.rfidUnauthorizedLineMaterial;

  const line = new THREE.Line(geom, mat);
  scene.add(line);

  // Auto clean up after 4.0 seconds
  const timer = setTimeout(() => {
    scene.remove(line);
    geom.dispose();
  }, 4000);

  return () => {
    clearTimeout(timer);
    scene.remove(line);
    geom.dispose();
  };
}

/**
 * Builds the entire 3D warehouse environment:
 * Floor, zone pathways, loading docks, safety markings, and 16 rack assemblies (A1..D4).
 */
export function createWarehouseScene(materials: TwinMaterialsManager): TwinSceneContext {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf8fafc); // Premium light slate background

  const disposables = {
    geometries: [] as THREE.BufferGeometry[],
    textures: [] as THREE.Texture[],
  };

  const rackNodes = new Map<string, RackMeshNode>();
  const interactiveMeshes: THREE.Mesh[] = [];

  // ==========================================
  // 1. LIGHTING (Enterprise Daylight)
  // ==========================================
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.75);
  scene.add(ambientLight);

  const hemiLight = new THREE.HemisphereLight(0xffffff, 0xe2e8f0, 0.45);
  hemiLight.position.set(0, 40, 0);
  scene.add(hemiLight);

  const dirLight = new THREE.DirectionalLight(0xffffff, 0.85);
  dirLight.position.set(24, 42, 28);
  dirLight.castShadow = true;
  dirLight.shadow.mapSize.width = 2048;
  dirLight.shadow.mapSize.height = 2048;
  dirLight.shadow.camera.near = 10;
  dirLight.shadow.camera.far = 120;
  const shadowRange = 32;
  dirLight.shadow.camera.left = -shadowRange;
  dirLight.shadow.camera.right = shadowRange;
  dirLight.shadow.camera.top = shadowRange;
  dirLight.shadow.camera.bottom = -shadowRange;
  dirLight.shadow.bias = -0.0005;
  scene.add(dirLight);

  // ==========================================
  // 2. FLOOR SLAB & AISLE MARKINGS
  // ==========================================
  const floorGeom = new THREE.PlaneGeometry(54, 50);
  disposables.geometries.push(floorGeom);
  const floor = new THREE.Mesh(floorGeom, materials.floorMaterial);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // Subtle floor grid helper for spatial depth
  const grid = new THREE.GridHelper(50, 25, 0xcbd5e1, 0xe2e8f0);
  grid.position.y = 0.01;
  scene.add(grid);

  // Central Forklift Main Highway Lane (Cross Aisle)
  const mainAisleGeom = new THREE.PlaneGeometry(3.6, 44);
  disposables.geometries.push(mainAisleGeom);
  const mainAisle = new THREE.Mesh(mainAisleGeom, materials.aisleMarkingMaterial);
  mainAisle.rotation.x = -Math.PI / 2;
  mainAisle.position.set(0, 0.02, 0);
  scene.add(mainAisle);

  // ==========================================
  // 3. LOADING DOCK AREA (Receiving & Dispatch)
  // ==========================================
  const dockWidth = 10;
  const dockDepth = 6;
  const dockPadGeom = new THREE.PlaneGeometry(dockWidth, dockDepth);
  disposables.geometries.push(dockPadGeom);

  // Receiving Staging Pad (Top Left: Z = -21, X = -10)
  const receivingPad = new THREE.Mesh(dockPadGeom, materials.dockStagingMaterial);
  receivingPad.rotation.x = -Math.PI / 2;
  receivingPad.position.set(-11, 0.03, -20.5);
  scene.add(receivingPad);

  // Dispatch Staging Pad (Top Right: Z = -21, X = 10)
  const dispatchPad = new THREE.Mesh(dockPadGeom, materials.dockStagingMaterial);
  dispatchPad.rotation.x = -Math.PI / 2;
  dispatchPad.position.set(11, 0.03, -20.5);
  scene.add(dispatchPad);

  // Dock Door Framing Wall (Rear elevation Z = -24)
  const dockWallGeom = new THREE.BoxGeometry(50, 4.5, 0.4);
  disposables.geometries.push(dockWallGeom);
  const dockWall = new THREE.Mesh(dockWallGeom, materials.wallMaterial);
  dockWall.position.set(0, 2.25, -24);
  scene.add(dockWall);

  // 4 Roll-Up Dock Doors (Bays 01, 02, 03, 04)
  const doorGeom = new THREE.BoxGeometry(4.5, 3.4, 0.1);
  disposables.geometries.push(doorGeom);
  const doorMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.5 });
  disposables.geometries.push(doorGeom);

  const doorPositions = [-16, -7, 7, 16];
  doorPositions.forEach((dx) => {
    const door = new THREE.Mesh(doorGeom, doorMat);
    door.position.set(dx, 1.7, -23.7);
    scene.add(door);
  });

  // Floor Labels for Docks
  const recTex = createZoneFloorTexture('RECEIVING DOCKS (BAY 01 - 02)');
  disposables.textures.push(recTex);
  const recFloorLabelMat = new THREE.MeshBasicMaterial({ map: recTex, transparent: true });
  const recFloorLabel = new THREE.Mesh(new THREE.PlaneGeometry(12, 3), recFloorLabelMat);
  recFloorLabel.rotation.x = -Math.PI / 2;
  recFloorLabel.position.set(-11, 0.04, -20.5);
  scene.add(recFloorLabel);

  const dispTex = createZoneFloorTexture('DISPATCH DOCKS (BAY 03 - 04)');
  disposables.textures.push(dispTex);
  const dispFloorLabelMat = new THREE.MeshBasicMaterial({ map: dispTex, transparent: true });
  const dispFloorLabel = new THREE.Mesh(new THREE.PlaneGeometry(12, 3), dispFloorLabelMat);
  dispFloorLabel.rotation.x = -Math.PI / 2;
  dispFloorLabel.position.set(11, 0.04, -20.5);
  scene.add(dispFloorLabel);

  // ==========================================
  // 4. 16 RACKS (A1–A4, B1–B4, C1–C4, D1–D4)
  // ==========================================
  // Layout coordinates:
  // Rows: A, B, C, D along Z axis
  // Cols: 1, 2 (Left of main highway) | 3, 4 (Right of main highway)
  const rowZMap: Record<string, number> = {
    A: -13.0,
    B: -5.0,
    C: 5.0,
    D: 13.0,
  };

  const colXMap: Record<number, number> = {
    1: -12.5,
    2: -5.5,
    3: 5.5,
    4: 12.5,
  };

  const rows = ['A', 'B', 'C', 'D'];
  const cols = [1, 2, 3, 4];
  let autoId = 1;

  rows.forEach((r) => {
    cols.forEach((c) => {
      const code = `${r}${c}`;
      const x = colXMap[c];
      const z = rowZMap[r];

      const rackNode = buildRackMesh(code, autoId++, materials, disposables);
      rackNode.group.position.set(x, 0, z);

      scene.add(rackNode.group);
      rackNodes.set(code, rackNode);
      interactiveMeshes.push(rackNode.hitBox);
    });
  });

  // ==========================================
  // 5. ZONE PERIMETER GROUND MARKERS
  // ==========================================
  // Add subtle zone identifier text projected onto floor
  const zoneTitles = [
    { title: 'ZONE: FAST MOVING (ROW A)', x: 0, z: -13.0 },
    { title: 'ZONE: SLOW & EXPIRY (ROW B)', x: 0, z: -5.0 },
    { title: 'ZONE: PROMOTION (ROW C)', x: 0, z: 5.0 },
    { title: 'ZONE: DISPATCH STAGING (ROW D)', x: 0, z: 13.0 },
  ];

  zoneTitles.forEach((zInfo) => {
    const zTex = createZoneFloorTexture(zInfo.title);
    disposables.textures.push(zTex);
    const zMat = new THREE.MeshBasicMaterial({ map: zTex, transparent: true });
    const zMesh = new THREE.Mesh(new THREE.PlaneGeometry(16, 2.4), zMat);
    zMesh.rotation.x = -Math.PI / 2;
    zMesh.position.set(zInfo.x, 0.03, zInfo.z + 3.4);
    scene.add(zMesh);
  });

  const deviceNodes = new Map<string, DeviceMeshNode>();
  const aiNodes = new Map<string, AIFindingMeshNode>();
  const decisionNodes = new Map<string, DecisionMeshNode>();

  return {
    scene,
    materials,
    rackNodes,
    deviceNodes,
    aiNodes,
    decisionNodes,
    interactiveMeshes,
    triggerRfidMovement: (
      source: string | [number, number, number],
      target: string | [number, number, number],
      isAuthorized: boolean
    ) => {
      let srcPos: THREE.Vector3;
      let tgtPos: THREE.Vector3;

      if (Array.isArray(source)) {
        srcPos = new THREE.Vector3(source[0], Math.max(source[1], 1.5), source[2]);
      } else {
        const srcNode = rackNodes.get(source.toUpperCase());
        srcPos = srcNode
          ? new THREE.Vector3(srcNode.group.position.x, 2.5, srcNode.group.position.z)
          : new THREE.Vector3(-11, 2, -20);
      }

      if (Array.isArray(target)) {
        tgtPos = new THREE.Vector3(target[0], Math.max(target[1], 1.5), target[2]);
      } else {
        const tgtNode = rackNodes.get(target.toUpperCase());
        tgtPos = tgtNode
          ? new THREE.Vector3(tgtNode.group.position.x, 2.5, tgtNode.group.position.z)
          : new THREE.Vector3(11, 2, -20);
      }

      createRfidMovementArc(scene, materials, srcPos, tgtPos, isAuthorized);
    },
    dispose: () => {
      deviceNodes.forEach((d) => {
        scene.remove(d.group);
      });
      aiNodes.forEach((a) => {
        scene.remove(a.group);
      });
      decisionNodes.forEach((dec) => {
        scene.remove(dec.group);
      });
      disposables.geometries.forEach((g) => g.dispose());
      disposables.textures.forEach((t) => t.dispose());
      doorMat.dispose();
      recFloorLabelMat.dispose();
      dispFloorLabelMat.dispose();
    },
  };
}

/**
 * Updates rack visual status and physical shelf occupancy in the scene based on external API data
 */
export function updateRackStates(
  rackNodes: Map<string, RackMeshNode>,
  materials: TwinMaterialsManager,
  racksData: RackTwinItem[],
  selectedRackCode: string | null,
  hoveredRackCode: string | null
): void {
  const dataMap = new Map<string, RackTwinItem>();
  racksData.forEach((r) => dataMap.set(r.rack_code.toUpperCase(), r));

  rackNodes.forEach((node, code) => {
    const item = dataMap.get(code.toUpperCase());
    const status: RackStatus | string = item ? item.status : 'UNKNOWN';
    node.currentStatus = status;

    const isSelected = selectedRackCode ? selectedRackCode.toUpperCase() === code.toUpperCase() : false;
    const isHovered = hoveredRackCode ? hoveredRackCode.toUpperCase() === code.toUpperCase() : false;

    node.isSelected = isSelected;
    node.isHovered = isHovered;

    // Real deterministic occupancy calculation
    const utilPct = item?.utilization_percentage ?? (item?.capacity ? (item.current_utilization / item.capacity) * 100 : 0);
    const { slots, isOverloaded } = item?.occupancySlots !== undefined
      ? { slots: item.occupancySlots, isOverloaded: !!item.isOverloaded }
      : calculateOccupancySlots(utilPct);

    // Dynamic visibility of physical shelf pallet positions (0 to 6 bays)
    if (node.palletBays && node.palletBays.length > 0) {
      node.palletBays.forEach((bayGroup, idx) => {
        bayGroup.visible = idx < slots;
      });
    }

    // Dynamic visibility of top overflow cluster (>100% capacity)
    if (node.overflowGroup) {
      node.overflowGroup.visible = isOverloaded || status === 'OVERLOADED';
    }

    // Determine status accent footing bar material
    if (isSelected) {
      node.statusMesh.material = materials.selectedMaterial;
      node.statusMesh.scale.set(1.08, 1.5, 1.08);
    } else if (isHovered) {
      node.statusMesh.material = materials.hoverMaterial;
      node.statusMesh.scale.set(1.04, 1.3, 1.04);
    } else {
      node.statusMesh.material = materials.getStatusMaterial(status);
      node.statusMesh.scale.set(1, 1, 1);
    }
  });
}

/**
 * Synchronizes IoT device 3D nodes with real-time devices data from API/WebSockets.
 */
export function updateDeviceStates(
  scene: THREE.Scene,
  deviceNodes: Map<string, DeviceMeshNode>,
  interactiveMeshes: THREE.Mesh[],
  materials: TwinMaterialsManager,
  devicesData: import('./iot-twin-adapter').IoTDeviceTwinState[],
  selectedDeviceId: string | null,
  hoveredDeviceId: string | null,
  showDevices: boolean = true
): void {
  const currentDeviceIds = new Set<string>();
  const disposables = {
    geometries: [] as THREE.BufferGeometry[],
    textures: [] as THREE.Texture[],
  };

  devicesData.forEach((device) => {
    if (!device.isSpatial || !device.spatialLocation) return;
    currentDeviceIds.add(device.deviceId);

    let node = deviceNodes.get(device.deviceId);
    if (!node) {
      node = buildDeviceMesh(device, materials, disposables);
      node.group.position.set(
        device.spatialLocation.x,
        device.spatialLocation.y,
        device.spatialLocation.z
      );
      scene.add(node.group);
      deviceNodes.set(device.deviceId, node);
      interactiveMeshes.push(node.hitBox);
    }

    // Toggle layer visibility
    node.group.visible = showDevices;

    const isSelected = selectedDeviceId === device.deviceId;
    const isHovered = hoveredDeviceId === device.deviceId;
    node.isSelected = isSelected;
    node.isHovered = isHovered;

    // Update status material
    const statusMat = materials.getDeviceStatusMaterial(
      device.status,
      device.hasActiveAlert,
      device.activeAlertSeverity
    );

    if (isSelected) {
      node.indicatorMesh.material = materials.selectedMaterial;
      node.indicatorMesh.scale.set(1.4, 1.4, 1.4);
    } else if (isHovered) {
      node.indicatorMesh.material = materials.hoverMaterial;
      node.indicatorMesh.scale.set(1.25, 1.25, 1.25);
    } else {
      node.indicatorMesh.material = statusMat;
      node.indicatorMesh.scale.set(1, 1, 1);
    }
  });

  // Clean up any nodes no longer present
  deviceNodes.forEach((node, id) => {
    if (!currentDeviceIds.has(id)) {
      scene.remove(node.group);
      const hitIdx = interactiveMeshes.indexOf(node.hitBox);
      if (hitIdx !== -1) interactiveMeshes.splice(hitIdx, 1);
      deviceNodes.delete(id);
    }
  });
}

/**
 * Creates dynamic floating label texture for AI spatial finding markers
 */
function createAILabelTexture(badgeText: string, subText?: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 100;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = 'rgba(15, 23, 42, 0.92)'; // High contrast dark slate badge
    ctx.beginPath();
    ctx.roundRect(8, 8, 240, 84, 14);
    ctx.fill();

    ctx.strokeStyle = '#6c4cf6';
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 30px monospace, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(badgeText, 128, subText ? 42 : 50);

    if (subText) {
      ctx.fillStyle = '#a78bfa';
      ctx.font = 'bold 18px sans-serif';
      ctx.fillText(subText, 128, 70);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  return texture;
}

/**
 * Builds a 3D AI spatial finding indicator mesh node (beacon + pulse ring + label).
 */
function buildAIFindingMesh(
  finding: import('./ai-twin-adapter').AITwinFinding,
  materials: TwinMaterialsManager,
  disposables: { geometries: THREE.BufferGeometry[]; textures: THREE.Texture[] }
): AIFindingMeshNode {
  const group = new THREE.Group();
  group.name = `AIFinding_${finding.id}`;

  const findingMat = materials.getAIFindingMaterial(finding.severity, finding.type);

  // 1. Core Beacon Sphere
  const beaconGeom = new THREE.SphereGeometry(0.35, 16, 16);
  disposables.geometries.push(beaconGeom);
  const beaconMesh = new THREE.Mesh(beaconGeom, findingMat);
  beaconMesh.position.set(0, 0, 0);
  group.add(beaconMesh);

  // 2. Halo Pulse Ring
  const ringGeom = new THREE.RingGeometry(0.45, 0.65, 24);
  disposables.geometries.push(ringGeom);
  const ringMat = new THREE.MeshBasicMaterial({
    color: finding.severity === 'CRITICAL' ? 0xef4444 : finding.severity === 'WARNING' ? 0xf59e0b : 0x6c4cf6,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.75,
  });
  const pulseRing = new THREE.Mesh(ringGeom, ringMat);
  pulseRing.rotation.x = -Math.PI / 2;
  pulseRing.position.set(0, -0.05, 0);
  group.add(pulseRing);

  // 3. Floating AI Label Sprite
  const badgeLabel = finding.type === 'VISION_DETECTION' || finding.type === 'VISION_AUDIT' ? 'CV DETECT' :
    finding.type === 'STOCKOUT_RISK' ? 'STOCKOUT' :
    finding.type === 'LOW_STOCK' ? 'LOW STOCK' :
    finding.type === 'EXPIRY_RISK' ? 'EXPIRY' :
    finding.type === 'FAST_MOVING' ? 'VELOCITY' : 'AI INSIGHT';
  const subLabel = finding.rackCode ? `Rack ${finding.rackCode}` : finding.productName ? finding.productName.slice(0, 14) : undefined;

  const labelTex = createAILabelTexture(badgeLabel, subLabel);
  disposables.textures.push(labelTex);
  const spriteMat = new THREE.SpriteMaterial({ map: labelTex, transparent: true });
  const labelSprite = new THREE.Sprite(spriteMat);
  labelSprite.position.set(0, 0.8, 0);
  labelSprite.scale.set(2.4, 0.95, 1);
  group.add(labelSprite);

  // 4. Raycaster Hitbox (Invisible enlarged box for clicking)
  const hitBoxGeom = new THREE.BoxGeometry(1.6, 1.8, 1.6);
  disposables.geometries.push(hitBoxGeom);
  const hitBoxMat = new THREE.MeshBasicMaterial({ visible: false });
  const hitBox = new THREE.Mesh(hitBoxGeom, hitBoxMat);
  hitBox.position.set(0, 0.3, 0);
  hitBox.userData = {
    isAiFinding: true,
    findingId: finding.id,
    rackCode: finding.rackCode || null,
  };
  group.add(hitBox);

  return {
    findingId: finding.id,
    type: finding.type,
    severity: finding.severity,
    group,
    hitBox,
    beaconMesh,
    pulseRing,
    labelSprite,
    rackCode: finding.rackCode,
    isSelected: false,
    isHovered: false,
  };
}

/**
 * Synchronizes AI Spatial Finding 3D nodes with real-time adapted findings data.
 */
export function updateAIFindings(
  scene: THREE.Scene,
  aiNodes: Map<string, AIFindingMeshNode>,
  interactiveMeshes: THREE.Mesh[],
  materials: TwinMaterialsManager,
  findingsData: import('./ai-twin-adapter').AITwinFinding[],
  selectedFindingId: string | null,
  hoveredFindingId: string | null,
  showAiLayer: boolean = true
): void {
  const currentFindingIds = new Set<string>();
  const disposables = {
    geometries: [] as THREE.BufferGeometry[],
    textures: [] as THREE.Texture[],
  };

  findingsData.forEach((finding) => {
    if (!finding.isSpatial || !finding.spatialCoordinates) return;
    currentFindingIds.add(finding.id);

    let node = aiNodes.get(finding.id);
    if (!node) {
      node = buildAIFindingMesh(finding, materials, disposables);
      // Position elevated above rack top beam (y + 1.6)
      node.group.position.set(
        finding.spatialCoordinates.x,
        finding.spatialCoordinates.y + 1.6,
        finding.spatialCoordinates.z
      );
      scene.add(node.group);
      aiNodes.set(finding.id, node);
      interactiveMeshes.push(node.hitBox);
    }

    // Toggle layer visibility
    node.group.visible = showAiLayer;

    const isSelected = selectedFindingId === finding.id;
    const isHovered = hoveredFindingId === finding.id;
    node.isSelected = isSelected;
    node.isHovered = isHovered;

    const findingMat = materials.getAIFindingMaterial(finding.severity, finding.type);

    if (isSelected) {
      node.beaconMesh.material = materials.selectedMaterial;
      node.beaconMesh.scale.set(1.5, 1.5, 1.5);
      node.pulseRing.scale.set(1.4, 1.4, 1.4);
    } else if (isHovered) {
      node.beaconMesh.material = materials.hoverMaterial;
      node.beaconMesh.scale.set(1.3, 1.3, 1.3);
      node.pulseRing.scale.set(1.2, 1.2, 1.2);
    } else {
      node.beaconMesh.material = findingMat;
      node.beaconMesh.scale.set(1, 1, 1);
      node.pulseRing.scale.set(1, 1, 1);
    }
  });

  // Clean up any nodes no longer present
  aiNodes.forEach((node, id) => {
    if (!currentFindingIds.has(id)) {
      scene.remove(node.group);
      const hitIdx = interactiveMeshes.indexOf(node.hitBox);
      if (hitIdx !== -1) interactiveMeshes.splice(hitIdx, 1);
      aiNodes.delete(id);
    }
  });
}

/**
 * Creates dynamic floating label texture for Executive Decision diamond nodes.
 */
function createDecisionLabelTexture(decisionType: string, riskLevel: string, autonomyState: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 280;
  canvas.height = 110;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    // Soft glass dark badge background
    ctx.fillStyle = 'rgba(15, 23, 42, 0.94)';
    ctx.beginPath();
    ctx.roundRect(8, 8, 264, 94, 16);
    ctx.fill();

    // Border color based on risk level
    const borderColor = riskLevel === 'CRITICAL' || riskLevel === 'HIGH'
      ? '#ef4444'
      : riskLevel === 'MEDIUM'
      ? '#f59e0b'
      : '#8b5cf6';
    ctx.strokeStyle = borderColor;
    ctx.lineWidth = 3.5;
    ctx.stroke();

    // Top: Decision Type (clean uppercase)
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 26px monospace, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(decisionType.slice(0, 15), 140, 42);

    // Bottom: Autonomy Badge
    const badgeText = `${riskLevel} • ${autonomyState.replace('_', ' ')}`;
    ctx.fillStyle = borderColor;
    ctx.font = 'bold 16px sans-serif';
    ctx.fillText(badgeText, 140, 74);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  return texture;
}

/**
 * Builds a 3D Executive Decision Diamond mesh node (octahedron diamond + pulsing halo ring + billboard sprite).
 */
function buildDecisionMesh(
  decision: import('./decision-twin-adapter').DecisionTwinState,
  materials: TwinMaterialsManager,
  disposables: { geometries: THREE.BufferGeometry[]; textures: THREE.Texture[] }
): DecisionMeshNode {
  const group = new THREE.Group();
  group.name = `ExecutiveDecision_${decision.id}`;

  const decisionMat = materials.getDecisionMaterial(decision.riskLevel, decision.status, decision.decisionType);

  // 1. Hovering Octahedral Diamond Mesh
  const diamondGeom = new THREE.OctahedronGeometry(0.48, 0);
  disposables.geometries.push(diamondGeom);
  const diamondMesh = new THREE.Mesh(diamondGeom, decisionMat);
  diamondMesh.position.set(0, 0, 0);
  diamondMesh.castShadow = true;
  group.add(diamondMesh);

  // 2. Halo Pulse Ring
  const ringGeom = new THREE.RingGeometry(0.55, 0.78, 24);
  disposables.geometries.push(ringGeom);
  const ringColor = decision.riskLevel === 'CRITICAL' || decision.riskLevel === 'HIGH'
    ? 0xef4444
    : decision.riskLevel === 'MEDIUM'
    ? 0xf59e0b
    : 0x8b5cf6;
  const ringMat = new THREE.MeshBasicMaterial({
    color: ringColor,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.8,
  });
  const haloRing = new THREE.Mesh(ringGeom, ringMat);
  haloRing.rotation.x = -Math.PI / 2;
  haloRing.position.set(0, -0.1, 0);
  group.add(haloRing);

  // 3. Floating Billboard Label Sprite
  const labelTex = createDecisionLabelTexture(decision.decisionType, decision.riskLevel, decision.autonomyState);
  disposables.textures.push(labelTex);
  const spriteMat = new THREE.SpriteMaterial({ map: labelTex, transparent: true });
  const labelSprite = new THREE.Sprite(spriteMat);
  labelSprite.position.set(0, 1.05, 0);
  labelSprite.scale.set(2.8, 1.1, 1);
  group.add(labelSprite);

  // 4. Raycaster Hitbox (Invisible enlarged box for clicking)
  const hitBoxGeom = new THREE.BoxGeometry(1.8, 2.2, 1.8);
  disposables.geometries.push(hitBoxGeom);
  const hitBoxMat = new THREE.MeshBasicMaterial({ visible: false });
  const hitBox = new THREE.Mesh(hitBoxGeom, hitBoxMat);
  hitBox.position.set(0, 0.4, 0);
  hitBox.userData = {
    isDecision: true,
    decisionId: decision.id,
    rackCode: decision.rackCode || null,
  };
  group.add(hitBox);

  return {
    decisionId: decision.id,
    decisionType: decision.decisionType,
    riskLevel: decision.riskLevel,
    group,
    hitBox,
    diamondMesh,
    haloRing,
    labelSprite,
    targetRack: decision.rackCode,
    targetZone: decision.zoneName,
    isSelected: false,
    isHovered: false,
  };
}

/**
 * Synchronizes Executive Decision 3D nodes with real-time adapted decision intelligence data.
 */
export function updateDecisions(
  scene: THREE.Scene,
  decisionNodes: Map<string, DecisionMeshNode>,
  interactiveMeshes: THREE.Mesh[],
  materials: TwinMaterialsManager,
  decisionsData: import('./decision-twin-adapter').DecisionTwinState[],
  selectedDecisionId: string | null,
  hoveredDecisionId: string | null,
  showDecisionLayer: boolean = true
): void {
  const currentDecisionIds = new Set<string>();
  const disposables = {
    geometries: [] as THREE.BufferGeometry[],
    textures: [] as THREE.Texture[],
  };

  decisionsData.forEach((decision) => {
    if (!decision.isSpatial || !decision.spatialCoordinates) return;
    currentDecisionIds.add(decision.id);

    let node = decisionNodes.get(decision.id);
    if (!node) {
      node = buildDecisionMesh(decision, materials, disposables);
      // Position elevated above rack/floor (y + 2.8)
      node.group.position.set(
        decision.spatialCoordinates.x,
        decision.spatialCoordinates.y + 2.8,
        decision.spatialCoordinates.z
      );
      scene.add(node.group);
      decisionNodes.set(decision.id, node);
      interactiveMeshes.push(node.hitBox);
    }

    // Toggle layer visibility
    node.group.visible = showDecisionLayer;

    const isSelected = selectedDecisionId === decision.id;
    const isHovered = hoveredDecisionId === decision.id;
    node.isSelected = isSelected;
    node.isHovered = isHovered;

    const decisionMat = materials.getDecisionMaterial(decision.riskLevel, decision.status, decision.decisionType);

    if (isSelected) {
      node.diamondMesh.material = materials.selectedMaterial;
      node.diamondMesh.scale.set(1.5, 1.5, 1.5);
      node.haloRing.scale.set(1.4, 1.4, 1.4);
    } else if (isHovered) {
      node.diamondMesh.material = materials.hoverMaterial;
      node.diamondMesh.scale.set(1.3, 1.3, 1.3);
      node.haloRing.scale.set(1.2, 1.2, 1.2);
    } else {
      node.diamondMesh.material = decisionMat;
      node.diamondMesh.scale.set(1, 1, 1);
      node.haloRing.scale.set(1, 1, 1);
    }
  });

  // Clean up any nodes no longer present
  decisionNodes.forEach((node, id) => {
    if (!currentDecisionIds.has(id)) {
      scene.remove(node.group);
      const hitIdx = interactiveMeshes.indexOf(node.hitBox);
      if (hitIdx !== -1) interactiveMeshes.splice(hitIdx, 1);
      decisionNodes.delete(id);
    }
  });
}


