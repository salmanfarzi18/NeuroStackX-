"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, 
  Tooltip as RechartsTooltip, Legend
} from 'recharts';
import { 
  Activity, RefreshCw, Play, AlertTriangle, Cpu, Layers, 
  Move, TrendingUp, DollarSign, Clock, Sparkles, Database, 
  AlertCircle, Shuffle, Gauge, Terminal, CheckCircle2, ChevronRight,
  Radio, Thermometer, Droplets, Scale, Wifi, ShieldAlert, ShieldCheck,
  Eye, Focus, ArrowRight
} from 'lucide-react';
import { Warehouse3DCanvas } from '../../../components/twin/Warehouse3DCanvas';
import { RackInspector } from '../../../components/twin/RackInspector';
import { DeviceInspector } from '../../../components/twin/DeviceInspector';
import { RFIDEventInspector } from '../../../components/twin/RFIDEventInspector';
import { AIInsightInspector } from '../../../components/twin/AIInsightInspector';
import { DecisionInspector } from '../../../components/twin/DecisionInspector';
import { TwinViewControls } from '../../../components/twin/TwinViewControls';
import { CameraViewMode, Warehouse3DHandle } from '../../../components/twin/twin-types';
import { adaptDigitalTwinDashboard, NormalizedRackTwinState } from '../../../components/twin/digital-twin-adapter';
import { 
  adaptIoTDevices, 
  IoTDeviceTwinState, 
  RFIDEventTwinState, 
  buildRFIDEventFromTelemetry, 
  calculateRackCoordinates 
} from '../../../components/twin/iot-twin-adapter';
import { adaptAIFindings, AITwinFinding } from '../../../components/twin/ai-twin-adapter';
import { adaptExecutiveDecisions, DecisionTwinState } from '../../../components/twin/decision-twin-adapter';
import { GlassCard, GlassCardHeader, GlassCardTitle, GlassCardContent } from '../../../components/ui/glass-card';
import { GlassButton } from '../../../components/ui/glass-button';

const Card = ({ children, className = '' }: any) => (
  <div className={`bg-[var(--bg-card)] border border-[var(--border-app)] rounded-2xl overflow-hidden shadow-xs hover:shadow-md transition-all duration-300 ${className}`}>
    {children}
  </div>
);

const CardHeader = ({ children, className = '' }: any) => (
  <div className={`p-4 flex flex-col space-y-1 border-b border-[var(--border-subtle)] bg-[var(--bg-table-header)] ${className}`}>
    {children}
  </div>
);

const CardTitle = ({ children, className = '' }: any) => (
  <h3 className={`text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5 ${className}`}>
    {children}
  </h3>
);

const CardContent = ({ children, className = '' }: any) => (
  <div className={`p-4 ${className}`}>
    {children}
  </div>
);

const Button = ({ children, className = '', onClick, disabled = false, variant = 'default' }: any) => (
  <button 
    onClick={onClick} 
    disabled={disabled}
    className={`inline-flex items-center justify-center rounded-xl text-xs font-semibold transition-all h-9 px-4 py-2 cursor-pointer gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed ${
      variant === 'destructive' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] hover:opacity-90 shadow-2xs' : 
      variant === 'success' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] hover:opacity-90 shadow-2xs' : 
      variant === 'outline' ? 'bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)] shadow-2xs' : 
      'bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white shadow-xs'
    } ${className}`}
  >
    {children}
  </button>
);

const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <div className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold tracking-wider uppercase select-none ${
    variant === 'outline' ? 'border-[var(--border-app)] text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)]' : 
    variant === 'success' ? 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]' : 
    variant === 'destructive' ? 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]' : 
    variant === 'warning' ? 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]' : 
    variant === 'info' ? 'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)]' : 
    'border-[var(--primary-purple-subtle)] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]'
  } ${className}`}>
    {children}
  </div>
);

export default function WarehouseTwinDashboard() {
  const { user } = useAuthStore();
  const { success: showSuccess, error: showError, info: showInfo } = useToast();
  const chartTheme = useChartTheme();

  const [loading, setLoading] = useState(true);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);

  // Core metrics
  const [healthData, setHealthData] = useState<any>(null);
  const [efficiency, setEfficiency] = useState<number>(0);
  const [racks, setRacks] = useState<NormalizedRackTwinState[]>([]);
  const [zones, setZones] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [optimizations, setOptimizations] = useState<any[]>([]);
  const [predictions, setPredictions] = useState<any>(null);
  const [statistics, setStatistics] = useState<any[]>([]);

  // Selection states
  const [selectedRack, setSelectedRack] = useState<NormalizedRackTwinState | null>(null);
  const selectedRackRef = useRef<NormalizedRackTwinState | null>(null);
  selectedRackRef.current = selectedRack;

  // IoT & RFID Twin states
  const [devices, setDevices] = useState<IoTDeviceTwinState[]>([]);
  const [selectedDevice, setSelectedDevice] = useState<IoTDeviceTwinState | null>(null);
  const selectedDeviceRef = useRef<IoTDeviceTwinState | null>(null);
  selectedDeviceRef.current = selectedDevice;

  const [rfidEvents, setRfidEvents] = useState<RFIDEventTwinState[]>([]);
  const [selectedRfidEvent, setSelectedRfidEvent] = useState<RFIDEventTwinState | null>(null);
  const [showDevicesLayer, setShowDevicesLayer] = useState<boolean>(true);

  // Phase 5: AI / ML & Computer Vision findings states
  const [aiFindings, setAiFindings] = useState<AITwinFinding[]>([]);
  const [selectedFinding, setSelectedFinding] = useState<AITwinFinding | null>(null);
  const selectedFindingRef = useRef<AITwinFinding | null>(null);
  selectedFindingRef.current = selectedFinding;
  const [showAiLayer, setShowAiLayer] = useState<boolean>(true);
  const [selectedAiFilter, setSelectedAiFilter] = useState<string>('ALL');

  // Phase 6: Multi-Agent & Executive Brain Decision states
  const [decisions, setDecisions] = useState<DecisionTwinState[]>([]);
  const [selectedDecision, setSelectedDecision] = useState<DecisionTwinState | null>(null);
  const selectedDecisionRef = useRef<DecisionTwinState | null>(null);
  selectedDecisionRef.current = selectedDecision;
  const [showDecisionLayer, setShowDecisionLayer] = useState<boolean>(true);
  const [selectedDecisionFilter, setSelectedDecisionFilter] = useState<string>('ALL');
  const [visibleSidebarDecisions, setVisibleSidebarDecisions] = useState<number>(60);
  const [visibleLedgerDecisions, setVisibleLedgerDecisions] = useState<number>(60);

  const [inspectorTab, setInspectorTab] = useState<'rack' | 'device' | 'rfid' | 'ai' | 'decision'>('rack');

  const [simulationScenario, setSimulationScenario] = useState<string>("DEMAND_DOUBLES");
  const [simulationResult, setSimulationResult] = useState<any>(null);

  // 3D Twin Viewport states
  const canvasRef = useRef<Warehouse3DHandle>(null);
  const [viewMode, setViewMode] = useState<CameraViewMode>('isometric');
  const [show2DMatrix, setShow2DMatrix] = useState<boolean>(false);

  const isStaff = user?.role === 'staff';

  const fetchTwinData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setSyncError(null);
    try {
      const [
        twinRes, devicesRes, telemetryRes, alertsRes,
        forecastRes, recoRes, riskRes, fastRes, slowRes, expiryRes,
        visionStatusRes, visionDetectionsRes, visionAuditsRes,
        decisionsRes
      ] = await Promise.allSettled([
        api.digitalTwin.dashboard(),
        api.iot.listDevices(),
        api.iot.getTelemetry(50),
        api.iot.getAlerts(false, 50),
        api.forecast.list(),
        api.agents.inventory.recommendations(),
        api.agents.risk.assessments(),
        api.agents.fastMoving.getAssessments(),
        api.agents.slowMoving.promotions(),
        api.agents.expiry.assessments(),
        api.vision.getStatus(),
        api.vision.getDetections(),
        api.vision.getAudits(),
        api.agents.executive.decisions(),
      ]);

      let adaptedRacks: NormalizedRackTwinState[] = [];

      if (twinRes.status === 'fulfilled' && twinRes.value) {
        const data = twinRes.value;
        const adapted = adaptDigitalTwinDashboard(data);
        adaptedRacks = adapted.racks;
        setHealthData(data.health);
        setEfficiency(data.efficiency);
        setRacks(adapted.racks);
        setZones(data.zones || []);
        setEvents(data.events || []);
        setOptimizations(data.optimizations || []);
        setPredictions(data.predictions);
        setStatistics(data.statistics || []);

        // Re-synchronize currently inspected rack with fresh backend data
        if (selectedRackRef.current?.rack_code) {
          const currentCode = selectedRackRef.current.rack_code;
          const fresh = adapted.racks.find((r) => r.rack_code === currentCode);
          if (fresh) {
            setSelectedRack(fresh);
          }
        }
      }

      // Ingest and adapt IoT Hardware Devices & Telemetry from backend
      const rawDevices = devicesRes.status === 'fulfilled' ? (devicesRes.value || []) : [];
      const rawTelemetry = telemetryRes.status === 'fulfilled' ? (telemetryRes.value || []) : [];
      const rawAlerts = alertsRes.status === 'fulfilled' ? (alertsRes.value || []) : [];

      const adaptedDevs = adaptIoTDevices(rawDevices, rawTelemetry, rawAlerts);
      setDevices(adaptedDevs);

      if (selectedDeviceRef.current?.deviceId) {
        const freshDev = adaptedDevs.find((d) => d.deviceId === selectedDeviceRef.current?.deviceId);
        if (freshDev) setSelectedDevice(freshDev);
      }

      // Build RFID events from telemetry and hardware gates
      const parsedRfidEvents: RFIDEventTwinState[] = [];
      for (const t of rawTelemetry) {
        const ev = buildRFIDEventFromTelemetry(t);
        if (ev) parsedRfidEvents.push(ev);
      }

      // Default baseline events for portal inspection if telemetry has no movements yet
      if (parsedRfidEvents.length === 0) {
        const entryGate = adaptedDevs.find((d) => d.deviceId === 'RFID-ENTRY-01');
        const exitGate = adaptedDevs.find((d) => d.deviceId === 'RFID-EXIT-01');
        if (entryGate) {
          parsedRfidEvents.push({
            eventId: 'rfid-seed-01',
            tagUid: 'TAG-8F49-A0',
            readerId: 'RFID-ENTRY-01',
            productId: 1,
            productName: 'Raw Materials Inbound Batch',
            previousLocation: 'Receiving Bay',
            newLocation: 'Rack A1',
            isAuthorized: true,
            authorizationReason: 'Scheduled inbound transfer approved by Procurement Plan.',
            timestamp: new Date().toISOString(),
            sourceCoords: [-18, 0.1, -16],
            targetCoords: calculateRackCoordinates('A1'),
          });
        }
        if (exitGate) {
          parsedRfidEvents.push({
            eventId: 'rfid-seed-02',
            tagUid: 'TAG-3B7C-99',
            readerId: 'RFID-EXIT-01',
            productId: 4,
            productName: 'High-Density Component C',
            previousLocation: 'Rack D4',
            newLocation: 'Dispatch Bay',
            isAuthorized: false,
            authorizationReason: 'UNAUTHORIZED: No dispatch ticket or transfer order found for this asset.',
            anomalyDetected: true,
            timestamp: new Date(Date.now() - 1000 * 60 * 12).toISOString(),
            sourceCoords: calculateRackCoordinates('D4'),
            targetCoords: [18, 0.1, 16],
          });
        }
      }
      setRfidEvents(parsedRfidEvents);

      // Phase 5: Normalize and correlate AI/ML & Computer Vision findings
      const rawForecasts = forecastRes.status === 'fulfilled' ? (forecastRes.value?.data || forecastRes.value || []) : [];
      const rawRecos = recoRes.status === 'fulfilled' ? (recoRes.value?.data || recoRes.value || []) : [];
      const rawRisks = riskRes.status === 'fulfilled' ? (riskRes.value?.data || riskRes.value || []) : [];
      const rawFast = fastRes.status === 'fulfilled' ? (fastRes.value?.data || fastRes.value || []) : [];
      const rawSlow = slowRes.status === 'fulfilled' ? (slowRes.value?.data || slowRes.value || []) : [];
      const rawExpiry = expiryRes.status === 'fulfilled' ? (expiryRes.value?.data || expiryRes.value || []) : [];
      const rawVisionStatus = visionStatusRes.status === 'fulfilled' ? visionStatusRes.value : null;
      const rawVisionDetections = visionDetectionsRes.status === 'fulfilled' ? (visionDetectionsRes.value?.data || visionDetectionsRes.value || []) : [];
      const rawVisionAudits = visionAuditsRes.status === 'fulfilled' ? (visionAuditsRes.value?.data || visionAuditsRes.value || []) : [];
      const rawPredictions = (twinRes.status === 'fulfilled' && twinRes.value?.predictions) ? twinRes.value.predictions : [];

      const adaptedFindings = adaptAIFindings({
        forecasts: Array.isArray(rawForecasts) ? rawForecasts : (rawForecasts.forecasts || []),
        inventoryRecommendations: Array.isArray(rawRecos) ? rawRecos : (rawRecos.recommendations || []),
        riskAssessments: Array.isArray(rawRisks) ? rawRisks : (rawRisks.assessments || []),
        fastMovingAssessments: Array.isArray(rawFast) ? rawFast : (rawFast.assessments || []),
        slowMovingPromotions: Array.isArray(rawSlow) ? rawSlow : (rawSlow.promotions || []),
        expiryAssessments: Array.isArray(rawExpiry) ? rawExpiry : (rawExpiry.assessments || []),
        visionStatus: rawVisionStatus,
        visionDetections: Array.isArray(rawVisionDetections) ? rawVisionDetections : (rawVisionDetections.detections || []),
        visionAudits: Array.isArray(rawVisionAudits) ? rawVisionAudits : (rawVisionAudits.audits || []),
        predictivePredictions: Array.isArray(rawPredictions) ? rawPredictions : [],
      });
      setAiFindings(adaptedFindings);

      if (selectedFindingRef.current?.id) {
        const freshFinding = adaptedFindings.find((f) => f.id === selectedFindingRef.current?.id);
        if (freshFinding) setSelectedFinding(freshFinding);
      }

      // Phase 6: Ingest and adapt real Executive Decisions & Multi-Agent Consensus
      const rawDecisions = decisionsRes.status === 'fulfilled'
        ? (decisionsRes.value?.data || decisionsRes.value || [])
        : [];
      const adaptedDecs = adaptExecutiveDecisions(
        Array.isArray(rawDecisions) ? rawDecisions : (rawDecisions.decisions || []),
        adaptedRacks
      );
      setDecisions(adaptedDecs);

      if (selectedDecisionRef.current?.id) {
        const freshDec = adaptedDecs.find((d) => d.id === selectedDecisionRef.current?.id);
        if (freshDec) setSelectedDecision(freshDec);
      }

    } catch (err: any) {
      console.warn("Error fetching digital twin data:", err);
      const errorMsg = err.response?.data?.detail || err.message || "Failed to synchronize with active digital twin nodes.";
      setSyncError(errorMsg);
      showError(errorMsg);
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    fetchTwinData();
  }, [fetchTwinData]);

  // Real-time WebSocket Gateway connection for silent live streaming
  useEffect(() => {
    let ws: WebSocket | null = null;
    let isMounted = true;

    try {
      const protocol = typeof window !== 'undefined' && window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const host = typeof window !== 'undefined' ? (window.location.hostname || '127.0.0.1') : '127.0.0.1';
      const wsUrl = `${protocol}//${host}:8000/api/iot/ws`;

      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        // Connected to IoT WebSocket stream
      };

      ws.onmessage = (event) => {
        if (!isMounted) return;
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'SENSOR_READING' && msg.data) {
            const reading = msg.data;
            setDevices((prev) =>
              prev.map((dev) => {
                if (dev.deviceId === reading.device_id) {
                  const updated = { ...dev };
                  const prevTel = dev.latestTelemetry || {
                    readingId: String(Date.now()),
                    deviceId: dev.deviceId,
                    timestamp: reading.timestamp || new Date().toISOString(),
                  };
                  if (reading.metric_name === 'temperature') {
                    updated.latestTelemetry = { ...prevTel, temperature: reading.numeric_value, timestamp: reading.timestamp || new Date().toISOString() };
                  } else if (reading.metric_name === 'humidity') {
                    updated.latestTelemetry = { ...prevTel, humidity: reading.numeric_value, timestamp: reading.timestamp || new Date().toISOString() };
                  } else if (reading.metric_name === 'weight') {
                    updated.latestTelemetry = { ...prevTel, weight: reading.numeric_value, timestamp: reading.timestamp || new Date().toISOString() };
                  }
                  return updated;
                }
                return dev;
              })
            );
          } else if (msg.type === 'ALERT' && msg.data) {
            const alert = msg.data;
            setDevices((prev) =>
              prev.map((dev) => {
                if (dev.deviceId === alert.device_id) {
                  return {
                    ...dev,
                    hasAlert: true,
                    alertSeverity: alert.severity === 'CRITICAL' ? 'CRITICAL' : 'WARNING',
                    activeAlerts: [
                      {
                        alertId: alert.id || Date.now(),
                        deviceId: alert.device_id,
                        severity: alert.severity || 'WARNING',
                        message: alert.message || 'Hardware alert triggered',
                        metricName: alert.metric_name || 'telemetry',
                        createdAt: alert.created_at || new Date().toISOString(),
                      },
                      ...dev.activeAlerts,
                    ],
                  };
                }
                return dev;
              })
            );
          } else if ((msg.type === 'RFID_SCAN' || msg.type === 'RFID_EVENT') && msg.data) {
            const rfidData = msg.data;
            const isAuth = rfidData.is_authorized ?? true;
            const source = (rfidData.source_coords || [-18, 0.1, -16]) as [number, number, number];
            const target = (rfidData.target_coords || [0, 0.1, 0]) as [number, number, number];

            // Trigger parabolic arc movement animation in 3D viewport
            canvasRef.current?.triggerRfidMovementAnimation(source, target, isAuth);

            const newEv: RFIDEventTwinState = {
              eventId: `rfid-${Date.now()}`,
              tagUid: rfidData.tag_uid || 'TAG-LIVE',
              readerId: rfidData.reader_id || 'RFID-LIVE',
              productId: rfidData.product_id,
              productName: rfidData.product_name || 'Scanned Freight Unit',
              previousLocation: rfidData.previous_location || 'Receiving Bay',
              newLocation: rfidData.new_location || 'Internal Rack',
              isAuthorized: isAuth,
              authorizationReason: rfidData.reason || (isAuth ? 'Verified by Orchestrator' : 'Unauthorized Movement Detected'),
              timestamp: new Date().toISOString(),
              sourceCoords: source,
              targetCoords: target,
            };

            setRfidEvents((prev) => [newEv, ...prev.slice(0, 19)]);
            if (!isAuth) {
              showError(`Security Alert: Unauthorized RFID movement detected at ${newEv.readerId}!`);
            }
          }
        } catch (err) {
          // ignore malformed frame
        }
      };

      ws.onerror = () => {
        // graceful offline fallback
      };
    } catch (e) {
      // ignore
    }

    return () => {
      isMounted = false;
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [showError]);

  const triggerRun = async () => {
    if (isStaff) {
      showError("Access Denied: Staff cannot execute manual twin updates.");
      return;
    }
    setRunningPipeline(true);
    showInfo("Executing Digital Twin analyzer pipeline...");
    try {
      const res = await api.digitalTwin.run();
      showSuccess(`Digital Twin engine updated successfully! Health Score: ${res.health.overall_score.toFixed(1)}%`);
      await fetchTwinData(true);
    } catch (err: any) {
      showError(err.message || "Failed to trigger Digital Twin run.");
    } finally {
      setRunningPipeline(false);
    }
  };

  const handleSimulate = async () => {
    if (isStaff) {
      showError("Access Denied: Staff cannot execute simulation scenarios.");
      return;
    }
    setSimulating(true);
    showInfo(`Initiating what-if simulation: ${simulationScenario.replace('_', ' ')}...`);
    try {
      const res = await api.digitalTwin.simulate(simulationScenario);
      setSimulationResult(res);
      showSuccess("Simulation generated successfully.");
    } catch (err: any) {
      showError(err.message || "Failed to run simulation.");
    } finally {
      setSimulating(false);
    }
  };

  const getRackStatusColor = (status: string) => {
    switch (status.toUpperCase()) {
      case 'OVERLOADED':
      case 'CRITICAL':
        return 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)] shadow-xs';
      case 'WARNING':
        return 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]';
      case 'HEALTHY':
        return 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]';
      case 'LOW UTILIZATION':
        return 'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)]';
      default:
        return 'border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)]';
    }
  };

  const getSeverityBadge = (severity: string) => {
    switch (severity.toUpperCase()) {
      case 'EMERGENCY':
        return <Badge variant="destructive">EMERGENCY</Badge>;
      case 'CRITICAL':
        return <Badge variant="destructive">CRITICAL</Badge>;
      case 'WARNING':
        return <Badge variant="warning">WARNING</Badge>;
      default:
        return <Badge variant="info">INFO</Badge>;
    }
  };

  if (loading && !healthData) {
    return (
      <div className="flex h-[70vh] items-center justify-center">
        <div className="text-center space-y-4">
          <Activity className="h-10 w-10 text-[var(--primary-purple)] animate-spin mx-auto" />
          <div className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] animate-pulse">
            Loading Virtual Warehouse Space Layout...
          </div>
        </div>
      </div>
    );
  }

  const overallHealth = healthData?.overall_score ?? 100.0;
  const invAccuracy = healthData?.inventory_accuracy ?? 100.0;
  const rackUtil = healthData?.rack_utilization ?? 0.0;
  const zoneUtil = healthData?.zone_utilization ?? 0.0;

  const healthLevel = overallHealth >= 90 ? 'EXCELLENT' : 
                      overallHealth >= 75 ? 'GOOD' :
                      overallHealth >= 50 ? 'WARNING' : 'CRITICAL';

  const healthColor = overallHealth >= 90 ? 'text-[var(--state-success)]' : 
                      overallHealth >= 75 ? 'text-[var(--primary-purple)]' :
                      overallHealth >= 50 ? 'text-[var(--state-warning)]' : 'text-[var(--state-error)]';

  const healthBg = overallHealth >= 90 ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)]' : 
                    overallHealth >= 75 ? 'bg-[var(--primary-purple-subtle)] border-[var(--border-app)]' :
                    overallHealth >= 50 ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]' : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]';

  // Prepare chart data (reverse statistics to chronological order)
  const chartData = [...statistics].reverse().map(s => ({
    date: new Date(s.date).toLocaleDateString([], { month: 'short', day: 'numeric' }),
    Health: s.warehouse_health_score,
    Efficiency: s.space_efficiency,
    Utilization: (s.rack_utilization + s.zone_utilization) / 2,
    Accuracy: s.inventory_accuracy
  }));

  // Coordinate-based sorting for 4x4 layout
  const rows = ['A', 'B', 'C', 'D'];
  const cols = ['1', '2', '3', '4'];

  const getRackByCoord = (r: string, c: string) => {
    const code = `${r}${c}`;
    return racks.find(rack => rack.rack_code === code);
  };

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-6 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--border-app)]">
              <Layers size={20} />
            </div>
            <h2 className="text-lg font-bold text-[var(--text-primary)] tracking-tight uppercase">
              Warehouse Digital Twin Engine
            </h2>
          </div>
          <div className="text-xs text-[var(--text-secondary)] mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span>Spatial Inventory Layout & Optimization Topology</span>
            <span className="hidden md:inline text-[var(--text-muted)]">•</span>
            <span className="flex items-center gap-1.5 text-[var(--state-success)] font-medium">
              <span className={`inline-block w-2 h-2 rounded-full ${runningPipeline ? 'bg-[var(--primary-purple)] animate-ping' : 'bg-[var(--state-success)] animate-pulse'}`}></span>
              Status: {runningPipeline ? 'Updating Spatial State...' : 'Connected (Live Node)'}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            onClick={() => fetchTwinData(true)}
            disabled={runningPipeline}
            title="Refresh current state"
          >
            <RefreshCw size={14} className={runningPipeline ? 'animate-spin' : ''} />
          </Button>
          <Button 
            onClick={triggerRun} 
            disabled={runningPipeline || isStaff}
            className={`relative ${runningPipeline ? 'animate-pulse' : ''}`}
            variant="purple"
          >
            <Play size={14} className={runningPipeline ? 'animate-spin' : ''} />
            {runningPipeline ? 'EXECUTING PIPELINE...' : 'RUN LIVE UPDATE'}
          </Button>
        </div>
      </div>

      {/* Synchronization Error Banner (Stage 15) */}
      {syncError && (
        <div className="p-4 rounded-2xl bg-[var(--state-error-bg)] border border-[var(--state-error-border)] flex items-center justify-between shadow-xs animate-in fade-in">
          <div className="flex items-center gap-2.5 text-[var(--state-error)] text-xs">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <div>
              <span className="font-bold uppercase tracking-wider block">Data Synchronization Error</span>
              <p className="mt-0.5">Unable to synchronize warehouse state: {syncError}</p>
            </div>
          </div>
          <Button 
            variant="destructive" 
            onClick={() => fetchTwinData(false)}
            className="shrink-0 text-xs h-8"
          >
            <RefreshCw size={12} className="mr-1.5" />
            Retry Sync
          </Button>
        </div>
      )}

      {/* Overview Status Panel */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5 bg-[var(--bg-card)] p-4.5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Twin Status</span>
          <Badge variant={healthData?.twin_status === 'HEALTHY' ? 'success' : 'warning'} className="mt-1">
            {healthData?.twin_status || 'HEALTHY'}
          </Badge>
        </div>
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Last Twin Run Time</span>
          <span className="text-xs font-mono font-bold text-[var(--text-primary)] block mt-1">{healthData?.last_run_time || 'N/A'}</span>
        </div>
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Total Racks</span>
          <span className="text-xs font-mono font-bold text-[var(--text-primary)] block mt-1">{healthData?.total_racks ?? 16} (A1-D4)</span>
        </div>
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Total Zones</span>
          <span className="text-xs font-mono font-bold text-[var(--text-primary)] block mt-1">{healthData?.total_zones ?? 6} Zones</span>
        </div>
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Products Mapped</span>
          <span className="text-xs font-mono font-bold text-[var(--text-primary)] block mt-1">{healthData?.total_products_mapped ?? 0} SKUs</span>
        </div>
        <div>
          <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Active Events</span>
          <span className="text-xs font-mono font-bold text-[var(--text-primary)] block mt-1">{healthData?.total_active_events ?? 0} Events</span>
        </div>
      </div>

      {/* KPI Panel */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Twin Health</span>
            <span className={`text-2xl font-mono font-black ${healthColor}`}>
              {overallHealth.toFixed(1)}%
            </span>
          </div>
          <div className={`mt-2 text-[10px] px-2 py-0.5 rounded border font-bold uppercase tracking-wider w-max ${healthBg} ${healthColor}`}>
            {healthLevel}
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Space Efficiency</span>
            <span className="text-2xl font-mono font-black text-[var(--primary-purple)]">
              {efficiency.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-[var(--bg-surface-elevated)] h-1.5 rounded-full overflow-hidden mt-2">
            <div className="h-full bg-[var(--primary-purple)]" style={{ width: `${efficiency}%` }}></div>
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Avg Rack Utilization</span>
            <span className="text-2xl font-mono font-black text-[var(--state-info)]">
              {rackUtil.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-[var(--bg-surface-elevated)] h-1.5 rounded-full overflow-hidden mt-2">
            <div className="h-full bg-[var(--state-info)]" style={{ width: `${Math.min(100, rackUtil)}%` }}></div>
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Zone Congestion</span>
            <span className="text-2xl font-mono font-black text-[var(--state-success)]">
              {zoneUtil.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-[var(--bg-surface-elevated)] h-1.5 rounded-full overflow-hidden mt-2">
            <div className="h-full bg-[var(--state-success)]" style={{ width: `${Math.min(100, zoneUtil)}%` }}></div>
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Inventory Accuracy</span>
            <span className="text-2xl font-mono font-black text-[var(--state-warning)]">
              {invAccuracy.toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-[var(--bg-surface-elevated)] h-1.5 rounded-full overflow-hidden mt-2">
            <div className="h-full bg-[var(--state-warning)]" style={{ width: `${invAccuracy}%` }}></div>
          </div>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Opt. Savings Potential</span>
            <span className="text-2xl font-mono font-black text-[var(--state-success)]">
              ${optimizations.reduce((acc, op) => acc + (op.savings || 0), 0).toFixed(0)}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">
            {optimizations.length} active relocation suggestions
          </span>
        </Card>
      </div>

      {/* ======================================================== */}
      {/* 3D WAREHOUSE DIGITAL TWIN CENTERPIECE & RACK INSPECTOR */}
      {/* ======================================================== */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* 3D Interactive Spatial Viewport (8 cols on lg) */}
        <div className="lg:col-span-8 space-y-4">
          <GlassCard className="relative overflow-hidden flex flex-col border border-[var(--border-app)] shadow-xs bg-[var(--bg-card)]">
            <GlassCardHeader className="flex flex-row items-center justify-between py-3.5 px-5 border-b border-[var(--border-subtle)] flex-wrap gap-3">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-lg bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--border-app)]">
                  <Layers size={15} />
                </div>
                <div>
                  <GlassCardTitle className="text-xs uppercase tracking-wider text-[var(--text-primary)] font-bold">
                    3D Isometric Warehouse Digital Twin
                  </GlassCardTitle>
                  <p className="text-[10px] text-[var(--text-muted)] font-mono">
                    Real-time Spatial Coordinate System • 16 Racks (A1–D4)
                  </p>
                </div>
              </div>

              {/* Status legend & Layer Controls */}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => setShowDevicesLayer(!showDevicesLayer)}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl text-[10px] font-bold tracking-wider uppercase border transition-all cursor-pointer ${
                    showDevicesLayer
                      ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/30 shadow-2xs'
                      : 'bg-[var(--bg-surface-elevated)] text-[var(--text-muted)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                  }`}
                  title="Toggle 3D IoT Hardware & Portal Markers"
                >
                  <Cpu size={12} />
                  <span>{showDevicesLayer ? 'IoT: ON' : 'IoT: OFF'}</span>
                </button>

                <button
                  onClick={() => setShowAiLayer(!showAiLayer)}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl text-[10px] font-bold tracking-wider uppercase border transition-all cursor-pointer ${
                    showAiLayer
                      ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/30 shadow-2xs'
                      : 'bg-[var(--bg-surface-elevated)] text-[var(--text-muted)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                  }`}
                  title="Toggle 3D AI & Computer Vision Spatial Beacons"
                >
                  <Sparkles size={12} />
                  <span>{showAiLayer ? 'AI Layer: ON' : 'AI Layer: OFF'}</span>
                </button>

                <button
                  onClick={() => setShowDecisionLayer(!showDecisionLayer)}
                  className={`flex items-center gap-1.5 px-2.5 py-1 rounded-xl text-[10px] font-bold tracking-wider uppercase border transition-all cursor-pointer ${
                    showDecisionLayer
                      ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/30 shadow-2xs'
                      : 'bg-[var(--bg-surface-elevated)] text-[var(--text-muted)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                  }`}
                  title="Toggle 3D Executive Decision Spatial Diamond Nodes"
                >
                  <Sparkles size={12} />
                  <span>{showDecisionLayer ? 'Decisions: ON' : 'Decisions: OFF'}</span>
                </button>

                <div className="hidden sm:flex items-center gap-2.5 text-[10px] font-bold uppercase font-mono text-[var(--text-secondary)] ml-1">
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-emerald-500 shadow-2xs"></span> Healthy</span>
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-500 shadow-2xs"></span> Warning</span>
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-rose-500 shadow-2xs"></span> Critical</span>
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-sky-500 shadow-2xs"></span> Low Util</span>
                </div>
              </div>
            </GlassCardHeader>

            <div className="relative h-[560px] w-full bg-[var(--bg-surface-elevated)]">
              <Warehouse3DCanvas
                ref={canvasRef}
                racks={racks}
                selectedRackCode={selectedRack?.rack_code || null}
                onSelectRack={(code) => {
                  if (!code) {
                    setSelectedRack(null);
                  } else {
                    const found = racks.find((r) => r.rack_code === code);
                    setSelectedRack(found || null);
                    setSelectedDevice(null);
                    setSelectedRfidEvent(null);
                    setSelectedFinding(null);
                    setSelectedDecision(null);
                    setInspectorTab('rack');
                  }
                }}
                devices={devices}
                selectedDeviceId={selectedDevice?.deviceId || null}
                onSelectDevice={(devId) => {
                  if (!devId) {
                    setSelectedDevice(null);
                  } else {
                    const found = devices.find((d) => d.deviceId === devId);
                    setSelectedDevice(found || null);
                    setSelectedRack(null);
                    setSelectedRfidEvent(null);
                    setSelectedFinding(null);
                    setSelectedDecision(null);
                    setInspectorTab('device');
                  }
                }}
                aiFindings={aiFindings}
                selectedFindingId={selectedFinding?.id || null}
                onSelectFinding={(fId) => {
                  if (!fId) {
                    setSelectedFinding(null);
                  } else {
                    const found = aiFindings.find((f) => f.id === fId);
                    setSelectedFinding(found || null);
                    setSelectedRack(null);
                    setSelectedDevice(null);
                    setSelectedRfidEvent(null);
                    setSelectedDecision(null);
                    setInspectorTab('ai');
                  }
                }}
                decisions={decisions}
                selectedDecisionId={selectedDecision ? String(selectedDecision.id) : null}
                onSelectDecision={(decId) => {
                  if (!decId) {
                    setSelectedDecision(null);
                  } else {
                    const found = decisions.find((d) => String(d.id) === String(decId));
                    setSelectedDecision(found || null);
                    setSelectedRack(null);
                    setSelectedDevice(null);
                    setSelectedRfidEvent(null);
                    setSelectedFinding(null);
                    setInspectorTab('decision');
                  }
                }}
                showDevices={showDevicesLayer}
                showRfidGates={showDevicesLayer}
                showAiLayer={showAiLayer}
                showDecisionLayer={showDecisionLayer}
                viewMode={viewMode}
                onViewModeChange={setViewMode}
                className="w-full h-full"
              />

              {/* Floating 3D View Controls */}
              <div className="absolute bottom-4 right-4 z-10">
                <TwinViewControls
                  currentView={viewMode}
                  onSetView={(mode) => {
                    setViewMode(mode);
                    canvasRef.current?.setViewMode(mode);
                  }}
                  onZoomIn={() => canvasRef.current?.zoomIn()}
                  onZoomOut={() => canvasRef.current?.zoomOut()}
                  onReset={() => {
                    setViewMode('isometric');
                    canvasRef.current?.resetView();
                    setSelectedRack(null);
                    setSelectedDevice(null);
                    setSelectedRfidEvent(null);
                    setSelectedFinding(null);
                    setSelectedDecision(null);
                  }}
                />
              </div>
            </div>

            {/* Viewport Footer Bar with 2D Quick Toggle */}
            <div className="flex items-center justify-between py-2.5 px-5 border-t border-[var(--border-subtle)] bg-[var(--bg-table-header)] text-xs">
              <div className="flex items-center gap-3 text-[11px] text-[var(--text-secondary)]">
                <span className="font-semibold text-[var(--text-primary)]">Inspecting:</span>
                {selectedRack ? (
                  <span className="font-mono font-black text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded border border-[var(--border-app)]">
                    RACK {selectedRack.rack_code} • {selectedRack.zone?.replace(/_/g, ' ')}
                  </span>
                ) : selectedDevice ? (
                  <span className="font-mono font-black text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded border border-[var(--border-app)]">
                    IOT NODE {selectedDevice.deviceId} • {selectedDevice.type}
                  </span>
                ) : selectedRfidEvent ? (
                  <span className="font-mono font-black text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded border border-[var(--border-app)]">
                    RFID SCAN {selectedRfidEvent.readerId} • {selectedRfidEvent.isAuthorized ? 'AUTHORIZED' : 'UNAUTHORIZED'}
                  </span>
                ) : selectedFinding ? (
                  <span className="font-mono font-black text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded border border-[var(--border-app)]">
                    AI INSIGHT: {selectedFinding.title.toUpperCase()} • {selectedFinding.severity}
                  </span>
                ) : selectedDecision ? (
                  <span className="font-mono font-black text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded border border-[var(--border-app)]">
                    DECISION #{selectedDecision.id}: {selectedDecision.finalDecision.toUpperCase()} • {selectedDecision.riskLevel}
                  </span>
                ) : (
                  <span className="text-[var(--text-muted)] italic">None (Click any 3D rack, IoT device, AI beacon, or Decision diamond to inspect)</span>
                )}
              </div>

              <GlassButton
                variant="ghost"
                size="sm"
                onClick={() => setShow2DMatrix(!show2DMatrix)}
                className="text-[11px]"
              >
                {show2DMatrix ? 'Hide 2D Matrix' : 'Show 2D Matrix'}
              </GlassButton>
            </div>
          </GlassCard>

          {/* Optional 2D Coordinate Matrix Accordion (Preserved functionality) */}
          {show2DMatrix && (
            <Card className="animate-in fade-in slide-in-from-top-2 duration-300">
              <CardHeader className="flex flex-row items-center justify-between py-3">
                <CardTitle>
                  <Layers size={14} className="text-[var(--primary-purple)]" />
                  2D Coordinates Reference Matrix
                </CardTitle>
                <Badge variant="outline">2D OVERVIEW</Badge>
              </CardHeader>
              <CardContent className="p-4">
                <div className="grid grid-cols-4 gap-3 max-w-2xl mx-auto">
                  {rows.map((row) =>
                    cols.map((col) => {
                      const rack = getRackByCoord(row, col);
                      const isSelected = selectedRack?.rack_code === `${row}${col}`;
                      const statusColor = rack ? getRackStatusColor(rack.status) : 'border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--text-muted)]';

                      return (
                        <button
                          key={`${row}${col}`}
                          onClick={() => {
                            const code = `${row}${col}`;
                            if (rack) {
                              setSelectedRack(rack);
                              setSelectedDevice(null);
                              setSelectedRfidEvent(null);
                              setSelectedFinding(null);
                              setSelectedDecision(null);
                              setInspectorTab('rack');
                            }
                            canvasRef.current?.focusRack(code);
                          }}
                          className={`p-2.5 rounded-xl border flex flex-col justify-between text-left transition-all cursor-pointer ${statusColor} ${
                            isSelected ? 'ring-2 ring-[var(--primary-purple)] scale-[1.02]' : 'hover:scale-[1.01]'
                          }`}
                        >
                          <div className="flex justify-between items-center w-full">
                            <span className="text-xs font-black font-mono text-[var(--text-primary)] bg-[var(--bg-card)] px-1.5 py-0.5 rounded shadow-2xs">
                              {row}{col}
                            </span>
                            <span className="text-[10px] font-bold font-mono text-[var(--text-primary)]">
                              {rack ? `${rack.utilization_percentage.toFixed(0)}%` : '0%'}
                            </span>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Soft Glass Dynamic Multi-Inspector (4 cols on lg) */}
        <div className="lg:col-span-4 flex flex-col space-y-2">
          {/* Inspector Mode Switcher Tabs */}
          <div className="flex items-center gap-1 bg-[var(--bg-card)] p-1 rounded-xl border border-[var(--border-app)] shadow-2xs">
            <button
              onClick={() => setInspectorTab('rack')}
              className={`flex-1 py-1.5 px-2 rounded-lg text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer flex items-center justify-center gap-1 ${
                inspectorTab === 'rack'
                  ? 'bg-[var(--btn-primary)] text-white shadow-xs'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Database size={11} />
              <span>Rack</span>
              {selectedRack && <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 ml-0.5" />}
            </button>

            <button
              onClick={() => setInspectorTab('device')}
              className={`flex-1 py-1.5 px-2 rounded-lg text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer flex items-center justify-center gap-1 ${
                inspectorTab === 'device'
                  ? 'bg-[var(--btn-primary)] text-white shadow-xs'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Cpu size={11} />
              <span>IoT</span>
              <span className="text-[9px] opacity-75 font-mono">({devices.length})</span>
            </button>

            <button
              onClick={() => setInspectorTab('rfid')}
              className={`flex-1 py-1.5 px-2 rounded-lg text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer flex items-center justify-center gap-1 ${
                inspectorTab === 'rfid'
                  ? 'bg-[var(--btn-primary)] text-white shadow-xs'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Radio size={11} />
              <span>RFID</span>
              <span className="text-[9px] opacity-75 font-mono">({rfidEvents.length})</span>
            </button>

            <button
              onClick={() => setInspectorTab('ai')}
              className={`flex-1 py-1.5 px-2 rounded-lg text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer flex items-center justify-center gap-1 ${
                inspectorTab === 'ai'
                  ? 'bg-[var(--btn-primary)] text-white shadow-xs'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Sparkles size={11} />
              <span>AI</span>
              <span className="text-[9px] opacity-75 font-mono">({aiFindings.length})</span>
            </button>

            <button
              onClick={() => setInspectorTab('decision')}
              className={`flex-1 py-1.5 px-2 rounded-lg text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer flex items-center justify-center gap-1 ${
                inspectorTab === 'decision'
                  ? 'bg-[var(--btn-primary)] text-white shadow-xs'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Sparkles size={11} />
              <span>Brain</span>
              <span className="text-[9px] opacity-75 font-mono">({decisions.length})</span>
            </button>
          </div>

          {/* Active Inspector Body */}
          <div className="flex-1">
            {inspectorTab === 'rack' && (
              <RackInspector
                rack={selectedRack}
                aiFindings={aiFindings}
                decisions={decisions}
                onSelectFinding={(finding) => {
                  setSelectedFinding(finding);
                  setSelectedDecision(null);
                  setInspectorTab('ai');
                  if (finding.rackCode) {
                    canvasRef.current?.focusRack(finding.rackCode);
                  } else if (finding.spatialCoordinates) {
                    canvasRef.current?.focusFinding(finding.id);
                  }
                }}
                onSelectDecision={(dec) => {
                  setSelectedDecision(dec);
                  setSelectedFinding(null);
                  setSelectedDevice(null);
                  setSelectedRfidEvent(null);
                  setInspectorTab('decision');
                  if (dec.isSpatial) {
                    canvasRef.current?.focusDecision(String(dec.id));
                  } else if (dec.rackCode) {
                    canvasRef.current?.focusRack(dec.rackCode);
                  }
                }}
                onClose={() => setSelectedRack(null)}
                onFocusRack={(code) => {
                  canvasRef.current?.focusRack(code);
                }}
                className="h-full min-h-[480px]"
              />
            )}

            {inspectorTab === 'device' && (
              selectedDevice ? (
                <DeviceInspector
                  device={selectedDevice}
                  onClose={() => setSelectedDevice(null)}
                  onFocusDevice={(id) => {
                    canvasRef.current?.focusDevice(id);
                  }}
                  className="h-full min-h-[480px]"
                />
              ) : (
                <GlassCard className="h-full min-h-[480px] flex flex-col">
                  <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-[var(--primary-purple)]" />
                      <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider">
                        Hardware Devices ({devices.length})
                      </span>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)] font-mono">Click to inspect in 3D</span>
                  </GlassCardHeader>
                  <GlassCardContent className="p-3 flex-1 overflow-y-auto space-y-2">
                    {devices.length === 0 ? (
                      <div className="text-center py-10 text-xs text-[var(--text-muted)]">
                        No IoT devices discovered in warehouse database.
                      </div>
                    ) : (
                      devices.map((dev) => (
                        <div
                          key={dev.deviceId}
                          onClick={() => {
                            setSelectedDevice(dev);
                            setSelectedRack(null);
                            setSelectedRfidEvent(null);
                            setSelectedFinding(null);
                            if (dev.isSpatial) canvasRef.current?.focusDevice(dev.deviceId);
                          }}
                          className="p-2.5 rounded-xl border text-xs cursor-pointer transition-all bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border-[var(--border-app)] shadow-2xs hover:shadow-xs"
                        >
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <span className={`w-2 h-2 rounded-full ${
                                dev.hasAlert ? 'bg-rose-500 animate-pulse' :
                                dev.status === 'ONLINE' ? 'bg-emerald-500' :
                                dev.status === 'WARNING' ? 'bg-amber-500' : 'bg-[var(--text-muted)]'
                              }`} />
                              <span className="font-mono font-bold text-[var(--text-primary)]">{dev.deviceId}</span>
                            </div>
                            <span className="text-[9px] font-bold uppercase tracking-wider text-[var(--text-secondary)] bg-[var(--bg-card)] px-1.5 py-0.5 rounded border border-[var(--border-subtle)]">
                              {dev.type.replace(/_/g, ' ')}
                            </span>
                          </div>
                          <div className="flex items-center justify-between mt-1 text-[10px] text-[var(--text-secondary)]">
                            <span>{dev.rackCode ? `Rack ${dev.rackCode}` : dev.zone}</span>
                            {dev.latestTelemetry?.temperature !== undefined && (
                              <span className="font-mono text-[var(--text-primary)] font-semibold">
                                {dev.latestTelemetry.temperature.toFixed(1)}°C
                              </span>
                            )}
                            {dev.latestTelemetry?.weight !== undefined && (
                              <span className="font-mono text-[var(--state-warning)] font-semibold">
                                {dev.latestTelemetry.weight.toFixed(1)} kg
                              </span>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                  </GlassCardContent>
                </GlassCard>
              )
            )}

            {inspectorTab === 'rfid' && (
              selectedRfidEvent ? (
                <RFIDEventInspector
                  event={selectedRfidEvent}
                  onClose={() => setSelectedRfidEvent(null)}
                  onReplayPath={(ev) => {
                    if (ev.sourceCoords && ev.targetCoords) {
                      canvasRef.current?.triggerRfidMovementAnimation(ev.sourceCoords, ev.targetCoords, ev.isAuthorized);
                    }
                  }}
                  className="h-full min-h-[480px]"
                />
              ) : (
                <GlassCard className="h-full min-h-[480px] flex flex-col">
                  <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Radio className="w-4 h-4 text-[var(--primary-purple)]" />
                      <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider">
                        RFID Portal Scans ({rfidEvents.length})
                      </span>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)] font-mono">Live telemetry feed</span>
                  </GlassCardHeader>
                  <GlassCardContent className="p-3 flex-1 overflow-y-auto space-y-2">
                    {rfidEvents.length === 0 ? (
                      <div className="text-center py-10 text-xs text-[var(--text-muted)]">
                        No recent RFID movements detected.
                      </div>
                    ) : (
                      rfidEvents.map((ev) => (
                        <div
                          key={ev.eventId}
                          onClick={() => {
                            setSelectedRfidEvent(ev);
                            setSelectedRack(null);
                            setSelectedDevice(null);
                            setSelectedFinding(null);
                            if (ev.sourceCoords && ev.targetCoords) {
                              canvasRef.current?.triggerRfidMovementAnimation(ev.sourceCoords, ev.targetCoords, ev.isAuthorized);
                            }
                          }}
                          className="p-2.5 rounded-xl border text-xs cursor-pointer transition-all bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border-[var(--border-app)] shadow-2xs hover:shadow-xs"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-mono font-bold text-[var(--text-primary)]">{ev.readerId}</span>
                            <span className={`text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border ${
                              ev.isAuthorized
                                ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]'
                                : 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]'
                            }`}>
                              {ev.isAuthorized ? 'AUTHORIZED' : 'UNAUTHORIZED'}
                            </span>
                          </div>
                          <div className="text-[11px] text-[var(--text-secondary)] mt-1 truncate">
                            {ev.productName || ev.tagUid}
                          </div>
                          <div className="flex items-center justify-between mt-1 text-[10px] text-[var(--text-muted)] font-mono">
                            <span>{ev.previousLocation} → {ev.newLocation}</span>
                            <span>{new Date(ev.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </GlassCardContent>
                </GlassCard>
              )
            )}

            {inspectorTab === 'ai' && (
              selectedFinding ? (
                <AIInsightInspector
                  finding={selectedFinding}
                  onClose={() => setSelectedFinding(null)}
                  onFocusFinding={(fId) => {
                    canvasRef.current?.focusFinding(fId);
                  }}
                  onFocusRack={(code) => {
                    canvasRef.current?.focusRack(code);
                  }}
                  onFocusSpatial={(finding) => {
                    if (finding.rackCode) {
                      canvasRef.current?.focusRack(finding.rackCode);
                    } else if (finding.spatialCoordinates) {
                      canvasRef.current?.focusFinding(finding.id);
                    }
                  }}
                  className="h-full min-h-[480px]"
                />
              ) : (
                <GlassCard className="h-full min-h-[480px] flex flex-col">
                  <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-[var(--primary-purple)]" />
                      <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider">
                        AI Insights ({aiFindings.length})
                      </span>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)] font-mono">Real model findings</span>
                  </GlassCardHeader>
                  <GlassCardContent className="p-3 flex-1 overflow-y-auto space-y-2">
                    {aiFindings.length === 0 ? (
                      <div className="text-center py-10 text-xs text-[var(--text-muted)]">
                        No AI findings currently available.
                      </div>
                    ) : (
                      aiFindings.map((finding) => (
                        <div
                          key={finding.id}
                          onClick={() => {
                            setSelectedFinding(finding);
                            setSelectedRack(null);
                            setSelectedDevice(null);
                            setSelectedRfidEvent(null);
                            if (finding.rackCode) {
                              canvasRef.current?.focusRack(finding.rackCode);
                            } else if (finding.spatialCoordinates) {
                              canvasRef.current?.focusFinding(finding.id);
                            }
                          }}
                          className="p-2.5 rounded-xl border text-xs cursor-pointer transition-all bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border-[var(--border-app)] shadow-2xs hover:shadow-xs"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-[var(--text-primary)] truncate max-w-[180px]">{finding.title}</span>
                            <span className={`text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border ${
                              finding.severity === 'CRITICAL' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]' :
                              finding.severity === 'WARNING' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]' :
                              finding.severity === 'HEALTHY' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]' :
                              'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--border-app)]'
                            }`}>
                              {finding.severity}
                            </span>
                          </div>
                          <div className="text-[10px] text-[var(--text-secondary)] mt-1 line-clamp-1">
                            {finding.description}
                          </div>
                          <div className="flex items-center justify-between mt-1 text-[9px] text-[var(--text-muted)] font-mono">
                            <span>{finding.locationName}</span>
                            <span className="text-[var(--primary-purple)] font-bold">{finding.modelStatus}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </GlassCardContent>
                </GlassCard>
              )
            )}

            {inspectorTab === 'decision' && (
              selectedDecision ? (
                <DecisionInspector
                  decision={selectedDecision}
                  onClose={() => setSelectedDecision(null)}
                  onFocusDecision={(id) => {
                    canvasRef.current?.focusDecision(id);
                  }}
                  onFocusRack={(code) => {
                    canvasRef.current?.focusRack(code);
                  }}
                  onDecisionUpdated={() => {
                    fetchTwinData(true);
                  }}
                  className="h-full min-h-[480px]"
                />
              ) : (
                <GlassCard className="h-full min-h-[480px] flex flex-col">
                  <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-[var(--primary-purple)]" />
                      <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider">
                        Executive Decisions ({decisions.length})
                      </span>
                    </div>
                    <span className="text-[10px] text-[var(--text-muted)] font-mono">Brain consensus</span>
                  </GlassCardHeader>
                  <GlassCardContent className="p-3 flex-1 overflow-y-auto space-y-2">
                    {decisions.length === 0 ? (
                      <div className="text-center py-10 text-xs text-[var(--text-muted)]">
                        No executive decisions currently recorded in warehouse database.
                      </div>
                    ) : (
                      <>
                        {decisions.slice(0, visibleSidebarDecisions).map((dec) => (
                          <div
                            key={dec.id}
                            onClick={() => {
                              setSelectedDecision(dec);
                              setSelectedRack(null);
                              setSelectedDevice(null);
                              setSelectedRfidEvent(null);
                              setSelectedFinding(null);
                              if (dec.isSpatial) {
                                canvasRef.current?.focusDecision(String(dec.id));
                              } else if (dec.rackCode) {
                                canvasRef.current?.focusRack(dec.rackCode);
                              }
                            }}
                            className="p-2.5 rounded-xl border text-xs cursor-pointer transition-all bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border-[var(--border-app)] shadow-2xs hover:shadow-xs"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-[var(--text-primary)] truncate max-w-[170px]">{dec.finalDecision}</span>
                              <span className={`text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border ${
                                dec.riskLevel === 'CRITICAL' || dec.riskLevel === 'HIGH' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]' :
                                dec.riskLevel === 'MEDIUM' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]' :
                                'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--border-app)]'
                              }`}>
                                {dec.riskLevel}
                              </span>
                            </div>
                            <div className="text-[10px] text-[var(--text-secondary)] mt-1 line-clamp-1">
                              {dec.decisionReason}
                            </div>
                            <div className="flex items-center justify-between mt-1 text-[9px] text-[var(--text-muted)] font-mono">
                              <span>{dec.rackCode ? `Rack ${dec.rackCode}` : (dec.zoneName || 'General')}</span>
                              <span className="text-[var(--primary-purple)] font-bold">{dec.autonomyState.replace(/_/g, ' ')}</span>
                            </div>
                          </div>
                        ))}
                        {decisions.length > visibleSidebarDecisions && (
                          <button
                            type="button"
                            onClick={() => setVisibleSidebarDecisions((prev) => prev + 60)}
                            className="w-full py-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] text-[11px] font-bold text-[var(--text-primary)] transition-colors cursor-pointer"
                          >
                            Show More Decisions ({decisions.length - visibleSidebarDecisions} remaining)
                          </button>
                        )}
                      </>
                    )}
                  </GlassCardContent>
                </GlassCard>
              )
            )}
          </div>
        </div>

      </div>

      {/* ======================================================== */}
      {/* REAL PHYSICAL IOT SENSORS & RFID PORTALS TELEMETRY BAR  */}
      {/* ======================================================== */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* IoT Hardware Telemetry Nodes (8 cols) */}
        <div className="lg:col-span-8">
          <Card className="h-full">
            <CardHeader className="flex flex-row items-center justify-between py-3">
              <div className="flex items-center gap-2">
                <Cpu size={15} className="text-[var(--primary-purple)]" />
                <CardTitle>Physical IoT Hardware Sensors & Spatial Nodes</CardTitle>
              </div>
              <Badge variant="outline">DATABASE TELEMETRY</Badge>
            </CardHeader>
            <CardContent className="p-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {devices.map((dev) => (
                  <div
                    key={dev.deviceId}
                    className="p-3 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)] shadow-2xs hover:shadow-xs transition-all flex flex-col justify-between space-y-2"
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-black text-xs text-[var(--text-primary)]">{dev.deviceId}</span>
                        <span className={`w-2 h-2 rounded-full ${
                          dev.hasAlert ? 'bg-rose-500 animate-pulse' :
                          dev.status === 'ONLINE' ? 'bg-emerald-500' :
                          dev.status === 'WARNING' ? 'bg-amber-500' : 'bg-[var(--text-muted)]'
                        }`} />
                      </div>
                      <span className="text-[10px] text-[var(--text-secondary)] font-medium block mt-0.5">
                        {dev.type.replace(/_/g, ' ')} • {dev.zone}
                      </span>
                    </div>

                    {/* Sensor value readout */}
                    <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)] text-xs font-mono">
                      {dev.latestTelemetry ? (
                        <div className="flex items-center justify-between text-[var(--text-primary)]">
                          {dev.latestTelemetry.temperature !== undefined && (
                            <span className="flex items-center gap-1">
                              <Thermometer size={12} className="text-[var(--state-error)]" />
                              {dev.latestTelemetry.temperature.toFixed(1)}°C
                            </span>
                          )}
                          {dev.latestTelemetry.humidity !== undefined && (
                            <span className="flex items-center gap-1">
                              <Droplets size={12} className="text-[var(--state-info)]" />
                              {dev.latestTelemetry.humidity.toFixed(1)}%
                            </span>
                          )}
                          {dev.latestTelemetry.weight !== undefined && (
                            <span className="flex items-center gap-1">
                              <Scale size={12} className="text-[var(--state-warning)]" />
                              {dev.latestTelemetry.weight.toFixed(1)} kg
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="text-[var(--text-muted)] text-[10px]">Awaiting sensor telemetry</span>
                      )}
                    </div>

                    <button
                      onClick={() => {
                        setSelectedDevice(dev);
                        setSelectedRack(null);
                        setSelectedRfidEvent(null);
                        setSelectedFinding(null);
                        setInspectorTab('device');
                        if (dev.isSpatial) canvasRef.current?.focusDevice(dev.deviceId);
                      }}
                      className="w-full py-1 rounded-lg text-[10px] font-bold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] hover:opacity-85 transition-colors cursor-pointer flex items-center justify-center gap-1"
                    >
                      <Focus size={11} />
                      <span>Focus & Inspect</span>
                    </button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* RFID Gateways & Live Portal Activity (4 cols) */}
        <div className="lg:col-span-4">
          <Card className="h-full flex flex-col justify-between">
            <CardHeader className="flex flex-row items-center justify-between py-3">
              <div className="flex items-center gap-2">
                <Radio size={15} className="text-[var(--primary-purple)]" />
                <CardTitle>RFID Gateways & Transfer Portal</CardTitle>
              </div>
              <Badge variant="outline">PORTAL MESH</Badge>
            </CardHeader>
            <CardContent className="p-4 space-y-3 flex-1 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="p-3 bg-[var(--state-success-bg)] border border-[var(--state-success-border)] rounded-xl">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-xs text-[var(--text-primary)]">RFID-ENTRY-01</span>
                    <span className="text-[9px] font-bold text-[var(--state-success)] bg-[var(--bg-card)] px-1.5 py-0.5 rounded border border-[var(--state-success-border)]">
                      RECEIVING BAY
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-1">
                    Monitors incoming raw materials and palleted components from suppliers.
                  </p>
                </div>

                <div className="p-3 bg-[var(--state-info-bg)] border border-[var(--state-info-border)] rounded-xl">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-xs text-[var(--text-primary)]">RFID-EXIT-01</span>
                    <span className="text-[9px] font-bold text-[var(--state-info)] bg-[var(--bg-card)] px-1.5 py-0.5 rounded border border-[var(--state-info-border)]">
                      DISPATCH BAY
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-1">
                    Validates outbound customer orders against approved dispatch manifests.
                  </p>
                </div>
              </div>

              {/* Demo / Interactive Replay Action */}
              <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl text-xs space-y-2">
                <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">
                  Interactive Portal Validation
                </span>
                <p className="text-[11px] text-[var(--text-secondary)] leading-snug">
                  Trigger a 3D animated RFID movement trajectory to test real-time digital twin spatial tracking:
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      canvasRef.current?.triggerRfidMovementAnimation([-18, 0.1, -16], [0, 0.1, 0], true);
                      setInspectorTab('rfid');
                    }}
                    className="flex-1 py-1.5 px-2 rounded-lg bg-[var(--btn-success)] hover:opacity-90 text-white font-bold text-[10px] uppercase tracking-wider transition-colors cursor-pointer shadow-2xs"
                  >
                    Authorized Pass
                  </button>
                  <button
                    onClick={() => {
                      canvasRef.current?.triggerRfidMovementAnimation([8, 0.1, 8], [18, 0.1, 16], false);
                      setInspectorTab('rfid');
                    }}
                    className="flex-1 py-1.5 px-2 rounded-lg bg-[var(--btn-error)] hover:opacity-90 text-white font-bold text-[10px] uppercase tracking-wider transition-colors cursor-pointer shadow-2xs"
                  >
                    Unauthorized Alert
                  </button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* ======================================================== */}
      {/* PHASE 5: AI/ML & COMPUTER VISION INTELLIGENCE PANEL     */}
      {/* ======================================================== */}
      <Card className="w-full">
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-3 px-5 border-b border-[var(--border-subtle)]">
          <div className="flex items-center gap-2.5">
            <div className="p-1.5 rounded-lg bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--border-app)]">
              <Sparkles size={16} />
            </div>
            <div>
              <CardTitle className="text-sm font-bold text-[var(--text-primary)]">
                AI & Computer Vision Intelligence Insights
              </CardTitle>
              <p className="text-[11px] text-[var(--text-secondary)] font-normal">
                Correlated findings across XGBoost forecasting models, safety stock agents, FEFO expiry, and YOLOv8 vision audits.
              </p>
            </div>
          </div>

          {/* Category Filter Pills */}
          <div className="flex items-center gap-1.5 flex-wrap">
            {['ALL', 'INVENTORY', 'DEMAND', 'RISK', 'VISION', 'EXPIRY'].map((cat) => {
              const count = cat === 'ALL' 
                ? aiFindings.length 
                : aiFindings.filter(f => f.source.toUpperCase().includes(cat) || f.type.toUpperCase().includes(cat)).length;

              return (
                <button
                  key={cat}
                  onClick={() => setSelectedAiFilter(cat)}
                  className={`px-2.5 py-1 rounded-xl text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer border ${
                    selectedAiFilter === cat
                      ? 'bg-[var(--btn-primary)] text-white border-[var(--btn-primary)] shadow-2xs'
                      : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {cat} <span className="opacity-75 font-mono text-[9px]">({count})</span>
                </button>
              );
            })}
          </div>
        </CardHeader>

        <CardContent className="p-5">
          {(() => {
            const filteredFindings = selectedAiFilter === 'ALL'
              ? aiFindings
              : aiFindings.filter(f => f.source.toUpperCase().includes(selectedAiFilter) || f.type.toUpperCase().includes(selectedAiFilter));

            if (filteredFindings.length === 0) {
              return (
                <div className="py-12 text-center text-xs text-[var(--text-muted)]">
                  No active findings match the selected filter category ({selectedAiFilter}).
                </div>
              );
            }

            return (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {filteredFindings.map((finding) => {
                  const isSelected = selectedFinding?.id === finding.id;

                  return (
                    <div
                      key={finding.id}
                      className={`p-3.5 rounded-2xl border transition-all flex flex-col justify-between space-y-3 ${
                        isSelected
                          ? 'border-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] shadow-sm ring-1 ring-[var(--primary-purple)]/40'
                          : 'border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] hover:shadow-2xs'
                      }`}
                    >
                      {/* Card Header: Source, Model Status, and Severity */}
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-[9px] font-black uppercase tracking-wider px-1.5 py-0.5 rounded bg-[var(--bg-card)] text-[var(--text-primary)] border border-[var(--border-subtle)]">
                              {finding.source.replace(/_/g, ' ')}
                            </span>
                            <span className={`text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border ${
                              finding.modelStatus === 'LIVE_MODEL' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]' :
                              finding.modelStatus === 'RULE_BASED' ? 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]' :
                              finding.modelStatus === 'STATISTICAL' ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--border-app)]' :
                              'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)]'
                            }`}>
                              {finding.modelStatus}
                            </span>
                          </div>
                          <h4 className="text-xs font-bold text-[var(--text-primary)] leading-snug pt-0.5">
                            {finding.title}
                          </h4>
                        </div>

                        <span className={`text-[9px] font-black uppercase tracking-wider px-2 py-0.5 rounded border shrink-0 ${
                          finding.severity === 'CRITICAL' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)] shadow-2xs' :
                          finding.severity === 'WARNING' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)] shadow-2xs' :
                          finding.severity === 'HEALTHY' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)] shadow-2xs' :
                          'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--border-app)] shadow-2xs'
                        }`}>
                          {finding.severity}
                        </span>
                      </div>

                      {/* Card Body: Summary */}
                      <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed line-clamp-2">
                        {finding.description}
                      </p>

                      {/* Card Metadata: Target Rack / Zone & Confidence */}
                      <div className="bg-[var(--bg-card)] p-2 rounded-xl border border-[var(--border-subtle)] text-[10px] space-y-1">
                        <div className="flex items-center justify-between text-[var(--text-secondary)]">
                          <span className="font-medium text-[var(--text-muted)]">Spatial Target:</span>
                          <span className="font-bold font-mono text-[var(--text-primary)]">
                            {finding.locationName}
                          </span>
                        </div>
                        <div className="flex items-center justify-between text-[var(--text-secondary)]">
                          <span className="font-medium text-[var(--text-muted)]">Model Confidence:</span>
                          <span className="font-mono font-bold text-[var(--primary-purple)]">
                            {finding.confidencePercentage}
                          </span>
                        </div>
                      </div>

                      {/* Action Footer */}
                      <div className="flex items-center gap-2 pt-1 border-t border-[var(--border-subtle)]">
                        <button
                          onClick={() => {
                            setSelectedFinding(finding);
                            setSelectedRack(null);
                            setSelectedDevice(null);
                            setSelectedRfidEvent(null);
                            setInspectorTab('ai');
                            if (finding.rackCode) {
                              canvasRef.current?.focusRack(finding.rackCode);
                            } else if (finding.spatialCoordinates) {
                              canvasRef.current?.focusFinding(finding.id);
                            }
                          }}
                          className="flex-1 py-1.5 rounded-xl text-[10px] font-bold tracking-wider uppercase text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] hover:opacity-85 border border-[var(--border-app)] transition-colors cursor-pointer flex items-center justify-center gap-1 shadow-2xs"
                        >
                          <Focus size={11} />
                          <span>Focus in 3D & Inspect</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            );
          })()}
        </CardContent>
      </Card>

      {/* ======================================================== */}
      {/* PHASE 6: EXECUTIVE DECISION INTELLIGENCE LEDGER          */}
      {/* ======================================================== */}
      <Card className="w-full">
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-3 px-5 border-b border-[var(--border-subtle)]">
          <div className="flex items-center gap-2.5">
            <div className="p-1.5 rounded-lg bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--border-app)]">
              <Sparkles size={16} />
            </div>
            <div>
              <CardTitle className="text-sm font-bold text-[var(--text-primary)]">
                Executive Decision Intelligence Ledger
              </CardTitle>
              <p className="text-[11px] text-[var(--text-secondary)] font-normal">
                Autonomous multi-agent consensus, deterministic conflict resolution, and risk-based governance.
              </p>
            </div>
          </div>

          {/* Decision Filter Pills */}
          <div className="flex items-center gap-1.5 flex-wrap">
            {['ALL', 'PROCURE', 'EXPIRY', 'MONITOR', 'REBALANCE', 'ANOMALY'].map((cat) => {
              const count = cat === 'ALL'
                ? decisions.length
                : decisions.filter(d => d.decisionType.toUpperCase().includes(cat) || d.finalDecision.toUpperCase().includes(cat)).length;

              return (
                <button
                  key={cat}
                  onClick={() => {
                    setSelectedDecisionFilter(cat);
                    setVisibleLedgerDecisions(60);
                  }}
                  className={`px-2.5 py-1 rounded-xl text-[10px] font-bold tracking-wider uppercase transition-all cursor-pointer border ${
                    selectedDecisionFilter === cat
                      ? 'bg-[var(--btn-primary)] text-white border-[var(--btn-primary)] shadow-2xs'
                      : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {cat} <span className="opacity-75 font-mono text-[9px]">({count})</span>
                </button>
              );
            })}
          </div>
        </CardHeader>

        <CardContent className="p-5">
          {(() => {
            const filteredDecisions = selectedDecisionFilter === 'ALL'
              ? decisions
              : decisions.filter(d => d.decisionType.toUpperCase().includes(selectedDecisionFilter) || d.finalDecision.toUpperCase().includes(selectedDecisionFilter));

            if (filteredDecisions.length === 0) {
              return (
                <div className="py-12 text-center text-xs text-[var(--text-muted)]">
                  No executive decisions match the selected filter category ({selectedDecisionFilter}).
                </div>
              );
            }

            return (
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
                  {filteredDecisions.slice(0, visibleLedgerDecisions).map((dec) => {
                  const isSelected = selectedDecision?.id === dec.id;
                  const agentNames = dec.agentFindings?.map(f => f.agentName) || [];

                  return (
                    <div
                      key={dec.id}
                      className={`p-3.5 rounded-2xl border transition-all flex flex-col justify-between space-y-3 ${
                        isSelected
                          ? 'border-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] shadow-sm ring-1 ring-[var(--primary-purple)]/40'
                          : 'border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] hover:shadow-2xs'
                      }`}
                    >
                      {/* Card Header */}
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-[9px] font-black uppercase tracking-wider px-1.5 py-0.5 rounded bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]">
                              DECISION #{dec.id}
                            </span>
                            <span className="text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border border-[var(--border-app)] bg-[var(--bg-card)] text-[var(--text-primary)]">
                              {dec.decisionType}
                            </span>
                          </div>
                          <h4 className="text-xs font-bold text-[var(--text-primary)] leading-snug pt-0.5">
                            {dec.finalDecision}
                          </h4>
                        </div>

                        <div className="flex flex-col items-end gap-1 shrink-0">
                          <span className={`text-[9px] font-black uppercase tracking-wider px-2 py-0.5 rounded border ${
                            dec.riskLevel === 'CRITICAL' || dec.riskLevel === 'HIGH' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]' :
                            dec.riskLevel === 'MEDIUM' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]' :
                            'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--border-app)]'
                          }`}>
                            {dec.riskLevel}
                          </span>
                          <span className={`text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded ${
                            dec.autonomyState === 'AUTO_APPROVED' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)]' :
                            dec.autonomyState === 'PENDING_APPROVAL' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]' :
                            'bg-[var(--bg-card)] text-[var(--text-secondary)]'
                          }`}>
                            {dec.autonomyState.replace(/_/g, ' ')}
                          </span>
                        </div>
                      </div>

                      {/* Card Body: Rationale */}
                      <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed line-clamp-2">
                        {dec.decisionReason}
                      </p>

                      {/* Multi-Agent Chips */}
                      {agentNames.length > 0 && (
                        <div className="flex items-center gap-1 flex-wrap">
                          <span className="text-[9px] font-medium text-[var(--text-muted)]">Agents:</span>
                          {agentNames.slice(0, 4).map((name) => (
                            <span
                              key={name}
                              className="text-[9px] font-mono font-bold bg-[var(--bg-card)] text-[var(--text-primary)] border border-[var(--border-subtle)] px-1.5 py-0.5 rounded"
                            >
                              {name.replace(/_agent/g, '').toUpperCase()}
                            </span>
                          ))}
                          {agentNames.length > 4 && (
                            <span className="text-[9px] text-[var(--text-muted)] font-mono">+{agentNames.length - 4}</span>
                          )}
                        </div>
                      )}

                      {/* Card Metadata: Target Rack / Zone & Confidence */}
                      <div className="bg-[var(--bg-card)] p-2 rounded-xl border border-[var(--border-subtle)] text-[10px] space-y-1">
                        <div className="flex items-center justify-between text-[var(--text-secondary)]">
                          <span className="font-medium text-[var(--text-muted)]">Spatial Target:</span>
                          <span className="font-bold font-mono text-[var(--text-primary)]">
                            {dec.rackCode ? `Rack ${dec.rackCode}` : (dec.zoneName || 'General Storage')}
                          </span>
                        </div>
                        <div className="flex items-center justify-between text-[var(--text-secondary)]">
                          <span className="font-medium text-[var(--text-muted)]">Consensus Confidence:</span>
                          <span className="font-mono font-bold text-[var(--primary-purple)]">
                            {dec.confidencePercentage || `${Math.round(dec.confidenceScore * 100)}%`}
                          </span>
                        </div>
                      </div>

                      {/* Action Footer */}
                      <div className="flex items-center gap-2 pt-1 border-t border-[var(--border-subtle)]">
                        <button
                          onClick={() => {
                            setSelectedDecision(dec);
                            setSelectedRack(null);
                            setSelectedDevice(null);
                            setSelectedRfidEvent(null);
                            setSelectedFinding(null);
                            setInspectorTab('decision');
                            if (dec.isSpatial) {
                              canvasRef.current?.focusDecision(String(dec.id));
                            } else if (dec.rackCode) {
                              canvasRef.current?.focusRack(dec.rackCode);
                            }
                          }}
                          className="flex-1 py-1.5 rounded-xl text-[10px] font-bold tracking-wider uppercase text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] hover:opacity-85 border border-[var(--border-app)] transition-colors cursor-pointer flex items-center justify-center gap-1 shadow-2xs"
                        >
                          <Focus size={11} />
                          <span>Focus in 3D & Inspect</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
                </div>
                {filteredDecisions.length > visibleLedgerDecisions && (
                  <div className="flex items-center justify-between pt-2 border-t border-[var(--border-subtle)]">
                    <span className="text-xs text-[var(--text-secondary)]">
                      Showing {Math.min(visibleLedgerDecisions, filteredDecisions.length)} of {filteredDecisions.length.toLocaleString()} decisions
                    </span>
                    <button
                      type="button"
                      onClick={() => setVisibleLedgerDecisions((prev) => prev + 60)}
                      className="px-4 py-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] text-xs font-bold text-[var(--text-primary)] transition-colors cursor-pointer"
                    >
                      Load 60 More ({(filteredDecisions.length - visibleLedgerDecisions).toLocaleString()} remaining)
                    </button>
                  </div>
                )}
              </div>
            );
          })()}
        </CardContent>
      </Card>

      {/* Heatmap & Zones Details */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Heatmap Section (5 cols) */}
        <div className="lg:col-span-5">
          <Card className="h-full">
            <CardHeader>
              <CardTitle>
                <Layers size={14} className="text-[var(--primary-purple)]" />
                Functional Zone Heatmaps
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {zones.length === 0 ? (
                // Hardened fallback
                <div className="p-8 text-center text-[var(--text-muted)] text-xs font-bold uppercase tracking-wider">
                  No zone data available
                </div>
              ) : (
                zones.map((zone) => {
                  const health = zone.health_score ?? 100.0;
                  const isCongested = zone.utilization_percentage >= 85;
                  
                  return (
                    <div 
                      key={zone.zone_type} 
                      className="p-3.5 rounded-lg border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] space-y-2 hover:border-[var(--primary-purple)]/40 transition-all"
                    >
                      <div className="flex justify-between items-center text-xs">
                        <div>
                          <span className="font-bold text-[var(--text-primary)] block">{zone.zone_name}</span>
                          <span className="text-[10px] text-[var(--text-muted)] uppercase tracking-widest">{zone.zone_type}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          {isCongested && <Badge variant="warning">Congestion Risk</Badge>}
                          <span className={`font-mono font-bold ${health >= 85 ? 'text-[var(--state-success)]' : 'text-[var(--state-warning)]'}`}>
                            Health: {health.toFixed(0)}%
                          </span>
                        </div>
                      </div>
                      
                      <div className="space-y-1">
                        <div className="flex justify-between text-[10px] text-[var(--text-secondary)] font-mono">
                          <span>Used Capacity: {zone.utilization} / {zone.capacity}</span>
                          <span>{zone.utilization_percentage.toFixed(1)}%</span>
                        </div>
                        
                        <div className="w-full bg-[var(--bg-card)] border border-[var(--border-subtle)] h-2 rounded-full overflow-hidden">
                          <div 
                            className={`h-full transition-all duration-500 ${
                              zone.utilization_percentage >= 90 ? 'bg-[var(--state-error)]' :
                              zone.utilization_percentage >= 75 ? 'bg-[var(--state-warning)]' :
                              'bg-[var(--primary-purple)]'
                            }`}
                            style={{ width: `${Math.min(100, zone.utilization_percentage)}%` }}
                          ></div>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </div>

        {/* Optimizations & Relocations (7 cols) */}
        <div className="lg:col-span-7">
          <Card className="h-full">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>
                <Move size={14} className="text-[var(--primary-purple)]" />
                Relocation & Space Optimizations
              </CardTitle>
              <Badge variant="outline">AI PROPOSALS</Badge>
            </CardHeader>
            <CardContent className="p-0">
              {optimizations.length === 0 ? (
                // Hardened fallback
                <div className="p-12 text-center text-[var(--text-muted)] text-xs font-bold uppercase tracking-wider">
                  No optimization data available
                </div>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] max-h-[460px] overflow-y-auto">
                  {optimizations.map((op, idx) => (
                    <div key={idx} className="p-4 hover:bg-[var(--bg-table-row-hover)] transition-colors flex flex-col md:flex-row justify-between items-start md:items-center gap-4 text-xs">
                      <div className="space-y-1.5 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-black border uppercase ${
                            op.type === 'FAST_MOVING' ? 'text-[var(--state-info)] border-[var(--state-info-border)] bg-[var(--state-info-bg)]' :
                            op.type === 'EXPIRY' ? 'text-[var(--state-error)] border-[var(--state-error-border)] bg-[var(--state-error-bg)]' :
                            'text-[var(--text-secondary)] border-[var(--border-app)] bg-[var(--bg-surface-elevated)]'
                          }`}>
                            {op.type}
                          </span>
                          <span className="text-[11px] text-[var(--text-primary)] font-bold">{op.product_name}</span>
                        </div>
                        
                        <p className="text-[var(--text-secondary)]">{op.reason}</p>
                        
                        <div className="flex items-center gap-2 text-[var(--text-muted)] font-mono text-[10px]">
                          <span>Route:</span>
                          <span className="text-[var(--text-primary)] bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] px-1.5 py-0.5 rounded font-semibold">{op.from_rack || 'N/A'}</span>
                          <ChevronRight size={10} className="text-[var(--text-muted)]" />
                          <span className="text-[var(--state-success)] bg-[var(--state-success-bg)] border border-[var(--state-success-border)] px-1.5 py-0.5 rounded font-semibold">{op.to_rack || 'N/A'}</span>
                        </div>
                      </div>

                      <div className="flex flex-col items-end gap-1.5 shrink-0 self-end md:self-center">
                        <span className="text-xs font-black text-[var(--state-success)] font-mono">
                          +${op.savings.toFixed(0)} Savings
                        </span>
                        <Badge variant="outline">PENDING RELOC</Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

      </div>

      {/* Alert Logs & Simulator Console */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Alert Logs (6 cols) */}
        <div className="lg:col-span-6">
          <Card className="h-full flex flex-col justify-between">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-[var(--state-error)]">
                <AlertCircle size={14} className="text-[var(--state-error)]" />
                Digital Twin Alert Center
              </CardTitle>
              <Badge variant="destructive">LOGS</Badge>
            </CardHeader>
            <CardContent className="p-0 flex-1 overflow-y-auto max-h-[350px]">
              {events.length === 0 ? (
                <div className="p-12 text-center text-[var(--text-muted)] text-xs">
                  No alerts currently registered.
                </div>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] font-mono text-[11px]">
                  {events.map((ev) => (
                    <div key={ev.id} className="p-3 hover:bg-[var(--bg-table-row-hover)] transition-colors space-y-1.5">
                      <div className="flex justify-between items-start gap-3">
                        <span className="font-bold text-[var(--text-primary)] text-xs">{ev.event_type}</span>
                        <div className="flex items-center gap-2 shrink-0">
                          {getSeverityBadge(ev.severity)}
                          <span className="text-[10px] text-[var(--text-muted)]">
                            {new Date(ev.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                      </div>
                      <p className="text-[var(--text-secondary)] leading-snug">{ev.description}</p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* What-If Simulator (6 cols) */}
        <div className="lg:col-span-6">
          <Card className="h-full flex flex-col justify-between">
            <CardHeader>
              <CardTitle>
                <Shuffle size={14} className="text-[var(--primary-purple)]" />
                What-If Simulation Sandbox
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-widest block">Select Simulation Scenario</label>
                <div className="flex gap-2">
                  <select 
                    value={simulationScenario}
                    onChange={(e) => setSimulationScenario(e.target.value)}
                    disabled={isStaff}
                    className="flex-1 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-lg text-xs p-2 text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)] disabled:opacity-50"
                  >
                    <option value="DEMAND_DOUBLES">Demand Doubles</option>
                    <option value="SUPPLIER_DELAY">Supplier Delay</option>
                    <option value="RACK_FAILURE">Rack Failure</option>
                    <option value="PROMOTION_SUCCESS">Promotion Success</option>
                    <option value="MASS_EXPIRY_EVENT">Mass Expiry Event</option>
                    <option value="INVENTORY_SHRINKAGE">Inventory Shrinkage</option>
                  </select>
                  
                  <Button 
                    onClick={handleSimulate}
                    disabled={simulating || isStaff}
                    variant="purple"
                  >
                    <Play size={12} className={simulating ? 'animate-spin' : ''} />
                    {simulating ? 'SIMULATING...' : 'RUN'}
                  </Button>
                </div>
              </div>

              {simulationResult ? (
                <div className="p-4 rounded-lg border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] space-y-4 text-xs animate-in fade-in duration-300">
                  <div className="flex justify-between items-start pb-2 border-b border-[var(--border-subtle)]">
                    <span className="font-bold text-[var(--text-primary)] uppercase tracking-wider">
                      Results: {simulationResult.scenario.replace('_', ' ')}
                    </span>
                    <span className={`font-mono font-black ${simulationResult.cost_impact >= 0 ? 'text-[var(--state-success)]' : 'text-[var(--state-error)]'}`}>
                      {simulationResult.cost_impact >= 0 ? '+' : ''}${simulationResult.cost_impact.toLocaleString()}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <span className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider block">Business Impact</span>
                      <p className="text-[var(--text-primary)] mt-0.5 leading-snug">{simulationResult.business_impact}</p>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider block">Operational Impact</span>
                      <p className="text-[var(--text-primary)] mt-0.5 leading-snug">{simulationResult.operational_impact}</p>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-[var(--border-subtle)] grid grid-cols-2 gap-4 text-[10px] font-mono">
                    <div className="flex justify-between">
                      <span className="text-[var(--text-secondary)]">Space Utilization Delta:</span>
                      <span className={simulationResult.space_impact <= 0 ? 'text-[var(--state-success)] font-bold' : 'text-[var(--state-warning)] font-bold'}>
                        {simulationResult.space_impact}%
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[var(--text-secondary)]">Financial Variance:</span>
                      <span className={simulationResult.cost_impact >= 0 ? 'text-[var(--state-success)] font-bold' : 'text-[var(--state-error)] font-bold'}>
                        {simulationResult.cost_impact >= 0 ? 'Surplus' : 'Deficit'}
                      </span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-12 text-center text-[var(--text-muted)] border border-dashed border-[var(--border-app)] rounded-lg text-xs">
                  Run a scenario above to inspect virtual business, cost, and layout impact metrics.
                </div>
              )}
            </CardContent>
          </Card>
        </div>

      </div>

      {/* Historical Trend Charts */}
      {chartData.length > 0 && (
        <Card className="w-full">
          <CardHeader>
            <CardTitle>Historical Twin Performance Trends</CardTitle>
          </CardHeader>
          <CardContent className="p-6">
            <div className="h-72 w-full min-w-0">
              <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={288}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                  <XAxis dataKey="date" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} domain={[50, 100]} />
                  <RechartsTooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                  />
                  <Legend wrapperStyle={chartTheme.legendStyle} />
                  <Line type="monotone" dataKey="Health" stroke={chartTheme.colors[0]} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                  <Line type="monotone" dataKey="Efficiency" stroke={chartTheme.colors[2]} strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="Utilization" stroke={chartTheme.colors[1]} strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="Accuracy" stroke={chartTheme.colors[3]} strokeWidth={1.5} strokeDasharray="5 5" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}

    </div>
  );
}
