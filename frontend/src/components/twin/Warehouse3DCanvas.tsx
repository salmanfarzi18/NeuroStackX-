"use client";

import React, { useRef, useEffect, useState, useCallback, useImperativeHandle, forwardRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Warehouse3DCanvasProps, Warehouse3DHandle, CameraViewMode } from './twin-types';
import { TwinMaterialsManager } from './twin-materials';
import { createWarehouseScene, updateRackStates, updateDeviceStates, updateAIFindings, updateDecisions, TwinSceneContext } from './twin-scene';
import { AlertCircle, Eye, Compass, RefreshCw, Cpu, BrainCircuit, ShieldCheck, Sparkles } from 'lucide-react';
import { IoTDeviceTwinState } from './iot-twin-adapter';
import { AITwinFinding } from './ai-twin-adapter';
import { DecisionTwinState } from './decision-twin-adapter';

export const Warehouse3DCanvas = forwardRef<Warehouse3DHandle, Warehouse3DCanvasProps>(
  ({
    racks = [],
    selectedRackCode = null,
    onSelectRack,
    devices = [],
    selectedDeviceId = null,
    onSelectDevice,
    aiFindings = [],
    selectedFindingId = null,
    onSelectFinding,
    decisions = [],
    selectedDecisionId = null,
    onSelectDecision,
    showDevices = true,
    showRfidGates = true,
    showAiLayer = true,
    showDecisionLayer = true,
    viewMode = 'isometric',
    onViewModeChange,
    className = '',
  }, ref) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [webglAvailable, setWebglAvailable] = useState<boolean>(true);
  const [initError, setInitError] = useState<string | null>(null);

  // References to keep across renders without triggering re-render
  const sceneContextRef = useRef<TwinSceneContext | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const materialsRef = useRef<TwinMaterialsManager | null>(null);
  const animationFrameIdRef = useRef<number | null>(null);
  const hoveredRackRef = useRef<string | null>(null);
  const hoveredDeviceRef = useRef<string | null>(null);
  const hoveredFindingRef = useRef<string | null>(null);
  const hoveredDecisionRef = useRef<string | null>(null);

  // Camera animation interpolation targets
  const targetCamPosRef = useRef<THREE.Vector3>(new THREE.Vector3(32, 38, 42));
  const targetLookAtRef = useRef<THREE.Vector3>(new THREE.Vector3(0, 0, 0));
  const isAnimatingCamRef = useRef<boolean>(false);

  // Focus on specific IoT device
  const focusDeviceById = useCallback((deviceId: string) => {
    const dNode = sceneContextRef.current?.deviceNodes?.get(deviceId);
    if (dNode) {
      const pos = dNode.group.position;
      targetLookAtRef.current.set(pos.x, pos.y, pos.z);
      targetCamPosRef.current.set(pos.x + 6, pos.y + 4.5, pos.z + 7);
      isAnimatingCamRef.current = true;
    }
  }, []);

  // Focus on specific AI finding
  const focusFindingById = useCallback((findingId: string) => {
    const aNode = sceneContextRef.current?.aiNodes?.get(findingId);
    if (aNode) {
      const pos = aNode.group.position;
      targetLookAtRef.current.set(pos.x, pos.y, pos.z);
      targetCamPosRef.current.set(pos.x + 7, pos.y + 4.5, pos.z + 8);
      isAnimatingCamRef.current = true;
    }
  }, []);

  // Focus on specific Executive Decision
  const focusDecisionById = useCallback((decisionId: string | number) => {
    const idStr = String(decisionId);
    const decNode = sceneContextRef.current?.decisionNodes?.get(idStr);
    if (decNode) {
      const pos = decNode.group.position;
      targetLookAtRef.current.set(pos.x, pos.y, pos.z);
      targetCamPosRef.current.set(pos.x + 8, pos.y + 5, pos.z + 8.5);
      isAnimatingCamRef.current = true;
    }
  }, []);

  // Update camera target based on viewMode, selectedRackCode, or selectedDeviceId
  const setCameraPreset = useCallback(
    (mode: CameraViewMode, focusRackCode?: string | null) => {
      const rackNodes = sceneContextRef.current?.rackNodes;

      if (mode === 'focused' && focusRackCode && rackNodes?.has(focusRackCode)) {
        const node = rackNodes.get(focusRackCode)!;
        const rackPos = node.group.position;
        targetLookAtRef.current.set(rackPos.x, 2.4, rackPos.z);
        // Position camera slightly offset to the front-right of the rack
        targetCamPosRef.current.set(rackPos.x + 9, 8.5, rackPos.z + 10);
        isAnimatingCamRef.current = true;
      } else if (mode === 'top') {
        targetLookAtRef.current.set(0, 0, 0);
        targetCamPosRef.current.set(0, 56, 0.05); // Slight Z offset to prevent gimbal lock
        isAnimatingCamRef.current = true;
      } else {
        // Isometric default
        targetLookAtRef.current.set(0, 0, 0);
        targetCamPosRef.current.set(32, 38, 42);
        isAnimatingCamRef.current = true;
      }
    },
    []
  );

  // React to viewMode, selectedRackCode, selectedDeviceId, selectedFindingId, and selectedDecisionId prop changes
  useEffect(() => {
    if (selectedDecisionId) {
      focusDecisionById(selectedDecisionId);
    } else if (selectedFindingId) {
      focusFindingById(selectedFindingId);
    } else if (selectedRackCode) {
      setCameraPreset('focused', selectedRackCode);
    } else if (selectedDeviceId) {
      focusDeviceById(selectedDeviceId);
    } else {
      setCameraPreset(viewMode);
    }
  }, [viewMode, selectedRackCode, selectedDeviceId, selectedFindingId, selectedDecisionId, setCameraPreset, focusDeviceById, focusFindingById, focusDecisionById]);

  // Expose imperative camera controls
  useImperativeHandle(
    ref,
    () => ({
      zoomIn: () => {
        if (controlsRef.current && cameraRef.current) {
          const dir = new THREE.Vector3();
          cameraRef.current.getWorldDirection(dir);
          cameraRef.current.position.addScaledVector(dir, 5);
          controlsRef.current.update();
        }
      },
      zoomOut: () => {
        if (controlsRef.current && cameraRef.current) {
          const dir = new THREE.Vector3();
          cameraRef.current.getWorldDirection(dir);
          cameraRef.current.position.addScaledVector(dir, -5);
          controlsRef.current.update();
        }
      },
      resetView: () => {
        setCameraPreset('isometric');
      },
      setViewMode: (mode: CameraViewMode) => {
        setCameraPreset(mode);
      },
      focusRack: (rackCode: string) => {
        setCameraPreset('focused', rackCode);
      },
      focusDevice: (deviceId: string) => {
        focusDeviceById(deviceId);
      },
      focusFinding: (findingId: string) => {
        focusFindingById(findingId);
      },
      focusDecision: (decisionId: string) => {
        focusDecisionById(decisionId);
      },
      triggerRfidMovementAnimation: (
        source: string | [number, number, number],
        target: string | [number, number, number],
        isAuthorized: boolean
      ) => {
        sceneContextRef.current?.triggerRfidMovement(source, target, isAuthorized);
      },
    }),
    [setCameraPreset, focusDeviceById, focusFindingById, focusDecisionById]
  );

  // Synchronize dynamic rack status from API with 3D scene
  useEffect(() => {
    if (sceneContextRef.current && materialsRef.current) {
      updateRackStates(
        sceneContextRef.current.rackNodes,
        materialsRef.current,
        racks,
        selectedRackCode,
        hoveredRackRef.current
      );
    }
  }, [racks, selectedRackCode]);

  // Synchronize dynamic IoT devices from API with 3D scene
  useEffect(() => {
    if (sceneContextRef.current && materialsRef.current) {
      updateDeviceStates(
        sceneContextRef.current.scene,
        sceneContextRef.current.deviceNodes,
        sceneContextRef.current.interactiveMeshes,
        materialsRef.current,
        devices,
        selectedDeviceId,
        hoveredDeviceRef.current,
        showDevices
      );
    }
  }, [devices, selectedDeviceId, showDevices]);

  // Synchronize dynamic AI/ML and CV findings with 3D scene
  useEffect(() => {
    if (sceneContextRef.current && materialsRef.current) {
      updateAIFindings(
        sceneContextRef.current.scene,
        sceneContextRef.current.aiNodes,
        sceneContextRef.current.interactiveMeshes,
        materialsRef.current,
        aiFindings,
        selectedFindingId,
        hoveredFindingRef.current,
        showAiLayer
      );
    }
  }, [aiFindings, selectedFindingId, showAiLayer]);

  // Synchronize dynamic Executive Decisions with 3D scene
  useEffect(() => {
    if (sceneContextRef.current && materialsRef.current) {
      updateDecisions(
        sceneContextRef.current.scene,
        sceneContextRef.current.decisionNodes,
        sceneContextRef.current.interactiveMeshes,
        materialsRef.current,
        decisions,
        selectedDecisionId,
        hoveredDecisionRef.current,
        showDecisionLayer
      );
    }
  }, [decisions, selectedDecisionId, showDecisionLayer]);

  // Main Three.js Lifecycle Setup
  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas || !webglAvailable) return;

    let width = container.clientWidth || 800;
    let height = container.clientHeight || 500;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({
        canvas,
        antialias: true,
        alpha: true,
        powerPreference: 'default',
        failIfMajorPerformanceCaveat: false,
      });
    } catch (err: any) {
      console.warn('[3D Twin Engine] WebGLRenderer instantiation failed:', err);
      setInitError(err?.message || 'WebGL initialization error');
      setWebglAvailable(false);
      return;
    }

    renderer.setSize(width, height);
    // Cap pixel ratio at 2 for enterprise laptops to maintain 60 FPS
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    rendererRef.current = renderer;

    // Camera setup (Perspective with tuned FOV for natural isometric appearance)
    const camera = new THREE.PerspectiveCamera(40, width / height, 1, 300);
    camera.position.copy(targetCamPosRef.current);
    camera.lookAt(targetLookAtRef.current);
    cameraRef.current = camera;

    // Orbit Controls
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.maxPolarAngle = Math.PI / 2 - 0.04; // Don't dip below ground
    controls.minDistance = 12;
    controls.maxDistance = 110;
    controls.target.copy(targetLookAtRef.current);
    controlsRef.current = controls;

    // Materials and Scene
    const materials = new TwinMaterialsManager();
    materialsRef.current = materials;

    const sceneContext = createWarehouseScene(materials);
    sceneContextRef.current = sceneContext;

    // Raycasting setup
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2(-9999, -9999);

    const getRaycastHits = (event: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(mouse, camera);
      return raycaster.intersectObjects(sceneContext.interactiveMeshes, false);
    };

    const handlePointerMove = (event: MouseEvent) => {
      const hits = getRaycastHits(event);
      if (hits.length > 0) {
        const topHit = hits[0];
        const decId = topHit.object.userData?.decisionId as string | undefined;
        const findingId = topHit.object.userData?.findingId as string;
        const devId = topHit.object.userData?.deviceId as string;
        const code = topHit.object.userData?.rackCode as string;

        if (decId !== undefined && decId !== null) {
          if (decId !== hoveredDecisionRef.current) {
            hoveredDecisionRef.current = decId;
            hoveredFindingRef.current = null;
            hoveredDeviceRef.current = null;
            hoveredRackRef.current = null;
            renderer.domElement.style.cursor = 'pointer';
            updateDecisions(
              sceneContext.scene,
              sceneContext.decisionNodes,
              sceneContext.interactiveMeshes,
              materials,
              decisions,
              selectedDecisionId,
              decId,
              showDecisionLayer
            );
          }
        } else if (findingId) {
          if (findingId !== hoveredFindingRef.current) {
            hoveredFindingRef.current = findingId;
            hoveredDecisionRef.current = null;
            hoveredDeviceRef.current = null;
            hoveredRackRef.current = null;
            renderer.domElement.style.cursor = 'pointer';
            updateAIFindings(
              sceneContext.scene,
              sceneContext.aiNodes,
              sceneContext.interactiveMeshes,
              materials,
              aiFindings,
              selectedFindingId,
              findingId,
              showAiLayer
            );
          }
        } else if (devId) {
          if (devId !== hoveredDeviceRef.current) {
            hoveredDeviceRef.current = devId;
            hoveredDecisionRef.current = null;
            hoveredFindingRef.current = null;
            hoveredRackRef.current = null;
            renderer.domElement.style.cursor = 'pointer';
            updateDeviceStates(
              sceneContext.scene,
              sceneContext.deviceNodes,
              sceneContext.interactiveMeshes,
              materials,
              devices,
              selectedDeviceId,
              devId,
              showDevices
            );
          }
        } else if (code) {
          if (code !== hoveredRackRef.current) {
            hoveredRackRef.current = code;
            hoveredDecisionRef.current = null;
            hoveredDeviceRef.current = null;
            hoveredFindingRef.current = null;
            renderer.domElement.style.cursor = 'pointer';
            updateRackStates(
              sceneContext.rackNodes,
              materials,
              racks,
              selectedRackCode,
              code
            );
          }
        }
      } else {
        let changed = false;
        if (hoveredDecisionRef.current !== null) {
          hoveredDecisionRef.current = null;
          changed = true;
          updateDecisions(
            sceneContext.scene,
            sceneContext.decisionNodes,
            sceneContext.interactiveMeshes,
            materials,
            decisions,
            selectedDecisionId,
            null,
            showDecisionLayer
          );
        }
        if (hoveredFindingRef.current !== null) {
          hoveredFindingRef.current = null;
          changed = true;
          updateAIFindings(
            sceneContext.scene,
            sceneContext.aiNodes,
            sceneContext.interactiveMeshes,
            materials,
            aiFindings,
            selectedFindingId,
            null,
            showAiLayer
          );
        }
        if (hoveredRackRef.current !== null) {
          hoveredRackRef.current = null;
          changed = true;
          updateRackStates(
            sceneContext.rackNodes,
            materials,
            racks,
            selectedRackCode,
            null
          );
        }
        if (hoveredDeviceRef.current !== null) {
          hoveredDeviceRef.current = null;
          changed = true;
          updateDeviceStates(
            sceneContext.scene,
            sceneContext.deviceNodes,
            sceneContext.interactiveMeshes,
            materials,
            devices,
            selectedDeviceId,
            null,
            showDevices
          );
        }
        if (changed) {
          renderer.domElement.style.cursor = 'default';
        }
      }
    };

    let pointerDownPos = { x: 0, y: 0 };
    const handlePointerDown = (event: MouseEvent) => {
      pointerDownPos = { x: event.clientX, y: event.clientY };
    };

    const handleClick = (event: MouseEvent) => {
      // Ignore click if mouse moved more than 5px during down/up (i.e. user dragged to orbit)
      const moveDist = Math.hypot(event.clientX - pointerDownPos.x, event.clientY - pointerDownPos.y);
      if (moveDist > 5) return;

      const hits = getRaycastHits(event);
      if (hits.length > 0) {
        const topHit = hits[0];
        const decId = topHit.object.userData?.decisionId as string | undefined;
        const findingId = topHit.object.userData?.findingId as string;
        const devId = topHit.object.userData?.deviceId as string;
        const code = topHit.object.userData?.rackCode as string;

        if (decId !== undefined && decId !== null) {
          if (onSelectDecision) onSelectDecision(decId);
          if (onSelectFinding) onSelectFinding(null);
          if (onSelectDevice) onSelectDevice(null);
          if (onSelectRack && code) onSelectRack(code);
          focusDecisionById(decId);
        } else if (findingId) {
          if (onSelectFinding) onSelectFinding(findingId);
          if (onSelectDecision) onSelectDecision(null);
          if (onSelectDevice) onSelectDevice(null);
          if (onSelectRack && code) onSelectRack(code);
          focusFindingById(findingId);
        } else if (devId) {
          if (onSelectDevice) onSelectDevice(devId);
          if (onSelectDecision) onSelectDecision(null);
          if (onSelectRack) onSelectRack(null);
          if (onSelectFinding) onSelectFinding(null);
          focusDeviceById(devId);
        } else if (code) {
          if (onSelectRack) onSelectRack(code);
          if (onSelectDecision) onSelectDecision(null);
          if (onSelectDevice) onSelectDevice(null);
          if (onSelectFinding) onSelectFinding(null);
          if (onViewModeChange) onViewModeChange('focused');
        }
      } else {
        // Clicked background / empty area
        if (onSelectRack) onSelectRack(null);
        if (onSelectDevice) onSelectDevice(null);
        if (onSelectFinding) onSelectFinding(null);
        if (onSelectDecision) onSelectDecision(null);
        if (onViewModeChange && viewMode === 'focused') {
          onViewModeChange('isometric');
        }
      }
    };

    const domElement = renderer.domElement;
    domElement.addEventListener('pointerdown', handlePointerDown);
    domElement.addEventListener('pointermove', handlePointerMove);
    domElement.addEventListener('click', handleClick);

    // Responsive Resize Handler with ResizeObserver
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const newW = entry.contentRect.width || container.clientWidth;
        const newH = entry.contentRect.height || container.clientHeight;
        if (newW > 0 && newH > 0) {
          camera.aspect = newW / newH;
          camera.updateProjectionMatrix();
          renderer.setSize(newW, newH);
        }
      }
    });
    resizeObserver.observe(container);

    // Render & Animation Loop
    let isActive = true;
    const animate = () => {
      if (!isActive) return;

      // Smooth camera transition lerp when target changes
      if (isAnimatingCamRef.current) {
        const camDistance = camera.position.distanceTo(targetCamPosRef.current);
        const lookDistance = controls.target.distanceTo(targetLookAtRef.current);

        camera.position.lerp(targetCamPosRef.current, 0.08);
        controls.target.lerp(targetLookAtRef.current, 0.08);

        if (camDistance < 0.05 && lookDistance < 0.05) {
          camera.position.copy(targetCamPosRef.current);
          controls.target.copy(targetLookAtRef.current);
          isAnimatingCamRef.current = false;
        }
      }

      controls.update();
      renderer.render(sceneContext.scene, camera);
      animationFrameIdRef.current = requestAnimationFrame(animate);
    };

    animationFrameIdRef.current = requestAnimationFrame(animate);

    // Initial rack status application
    updateRackStates(
      sceneContext.rackNodes,
      materials,
      racks,
      selectedRackCode,
      null
    );

    // Initial IoT device status application
    updateDeviceStates(
      sceneContext.scene,
      sceneContext.deviceNodes,
      sceneContext.interactiveMeshes,
      materials,
      devices,
      selectedDeviceId,
      null,
      showDevices
    );

    // Initial AI findings application
    updateAIFindings(
      sceneContext.scene,
      sceneContext.aiNodes,
      sceneContext.interactiveMeshes,
      materials,
      aiFindings,
      selectedFindingId,
      null,
      showAiLayer
    );

    // Initial Executive Decisions application
    updateDecisions(
      sceneContext.scene,
      sceneContext.decisionNodes,
      sceneContext.interactiveMeshes,
      materials,
      decisions,
      selectedDecisionId,
      null,
      showDecisionLayer
    );

    // Cleanup function on unmount
    return () => {
      isActive = false;
      if (animationFrameIdRef.current !== null) {
        cancelAnimationFrame(animationFrameIdRef.current);
      }
      resizeObserver.disconnect();
      domElement.removeEventListener('pointerdown', handlePointerDown);
      domElement.removeEventListener('pointermove', handlePointerMove);
      domElement.removeEventListener('click', handleClick);

      controls.dispose();
      sceneContext.dispose();
      materials.dispose();
      renderer.dispose();

      sceneContextRef.current = null;
      rendererRef.current = null;
      cameraRef.current = null;
      controlsRef.current = null;
      materialsRef.current = null;
    };
  }, []); // mount once

  // Fallback view when WebGL is unavailable or failed
  if (!webglAvailable || initError) {
    return (
      <div className={`flex flex-col items-center justify-center p-8 bg-[var(--bg-card)] border border-[var(--border-app)] rounded-2xl text-center min-h-[420px] ${className}`}>
        <div className="p-3 bg-[var(--state-warning-bg)] text-[var(--state-warning)] rounded-2xl border border-[var(--state-warning-border)] mb-3">
          <AlertCircle size={32} />
        </div>
        <h4 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          3D Digital Twin Unavailable on this Device
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-md mb-4">
          Hardware WebGL acceleration is currently disabled or unsupported. Warehouse state data continues to be accessible via the standard 2D layout below.
        </p>
        <div className="flex items-center gap-2 text-[10px] text-[var(--text-muted)] font-mono">
          <span>Renderer: Fallback mode</span>
          <span>•</span>
          <span>Status: Protected</span>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className={`relative w-full h-full min-h-[500px] overflow-hidden rounded-2xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] select-none ${className}`}
    >
      <canvas ref={canvasRef} className="w-full h-full block outline-none" />

      {/* Floating Canvas Badges */}
      <div className="absolute top-4 left-4 flex items-center gap-2 flex-wrap pointer-events-none">
        <div className="flex items-center gap-2 bg-[var(--bg-card)]/90 backdrop-blur-md px-3 py-1.5 rounded-xl border border-[var(--border-app)] shadow-xs">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[10px] font-bold text-[var(--text-primary)] tracking-wider uppercase font-mono">
            3D SPATIAL ENGINE ACTIVE
          </span>
        </div>
        <div className="bg-[var(--bg-card)]/85 backdrop-blur-md px-2.5 py-1.5 rounded-xl border border-[var(--border-app)] text-[10px] font-mono font-bold text-[var(--text-secondary)] shadow-xs">
          16 RACKS (A1–D4)
        </div>
        {devices.filter(d => d.isSpatial).length > 0 && (
          <div className="bg-[var(--bg-card)]/85 backdrop-blur-md px-2.5 py-1.5 rounded-xl border border-[var(--border-app)] text-[10px] font-mono font-bold text-[var(--text-secondary)] shadow-xs flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-[var(--text-muted)]" />
            <span>{devices.filter(d => d.isSpatial).length} IOT NODES</span>
          </div>
        )}
        {aiFindings.filter(f => f.isSpatial).length > 0 && (
          <div className="bg-[var(--bg-card)]/85 backdrop-blur-md px-2.5 py-1.5 rounded-xl border border-[var(--primary-purple)]/30 text-[10px] font-mono font-bold text-[var(--primary-purple)] shadow-xs flex items-center gap-1.5">
            <BrainCircuit size={12} className="text-[var(--primary-purple)]" />
            <span>{aiFindings.filter(f => f.isSpatial).length} AI NODES</span>
          </div>
        )}
        {decisions.filter(d => d.isSpatial).length > 0 && (
          <div className="bg-[var(--bg-card)]/85 backdrop-blur-md px-2.5 py-1.5 rounded-xl border border-[var(--primary-purple)]/40 text-[10px] font-mono font-bold text-[var(--primary-purple)] shadow-xs flex items-center gap-1.5">
            <Sparkles size={12} className="text-[var(--primary-purple)]" />
            <span>{decisions.filter(d => d.isSpatial).length} DECISIONS</span>
          </div>
        )}
      </div>

      {/* Subtle interaction guidance hint */}
      <div className="absolute bottom-4 left-4 bg-[var(--bg-card)]/85 backdrop-blur-md px-3 py-1.5 rounded-xl border border-[var(--border-app)] text-[10px] text-[var(--text-secondary)] font-medium pointer-events-none flex items-center gap-2 shadow-2xs">
        <Compass size={12} className="text-[var(--primary-purple)]" />
        <span>Drag to orbit • Scroll to zoom • Click rack, IoT node, AI marker, or Decision diamond to inspect</span>
      </div>
    </div>
  );
});

Warehouse3DCanvas.displayName = 'Warehouse3DCanvas';


