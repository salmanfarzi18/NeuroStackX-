"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../../../lib/api';
import { openWarehouseSocket } from '../../../lib/api-origin';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, 
  Tooltip as RechartsTooltip, Legend, AreaChart, Area
} from 'recharts';
import { 
  Activity, RefreshCw, Play, Pause, Square, AlertTriangle, Cpu, 
  Radio, Battery, HardDrive, Wifi, Bell, Shield, CheckCircle, 
  Camera, Zap, RefreshCcw, Send, Settings, BookOpen, Layers
} from 'lucide-react';

// Custom reusable components matching design system tokens
const Card = ({ children, className = '' }: any) => (
  <div className={`bg-[var(--bg-card)] border border-[var(--border-app)] rounded-xl overflow-hidden shadow-xs transition-all duration-300 hover:border-[var(--primary-purple)]/40 ${className}`}>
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
    className={`inline-flex items-center justify-center rounded-lg text-xs font-bold transition-all h-9 px-4 py-2 cursor-pointer gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed ${
      variant === 'destructive' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] hover:opacity-90' : 
      variant === 'success' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] hover:opacity-90' : 
      variant === 'outline' ? 'bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)]' :
      'bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white shadow-xs'
    } ${className}`}
  >
    {children}
  </button>
);

const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <div className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[10px] font-bold tracking-wider uppercase ${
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

interface Device {
  device_id: string;
  device_name: string;
  device_type: string;
  status: string;
  mac_address: string;
  ip_address: string;
  battery_level: number;
  signal_strength: number;
  warehouse_zone: string;
  rack_code: string;
  uptime: number;
  error_count: number;
}

interface Alert {
  id: number;
  device_id: string;
  alert_type: string;
  severity: string;
  description: string;
  resolved: boolean;
  created_at: string;
}

export default function IoTCommandCenter() {
  const { user } = useAuthStore();
  const { success: showSuccess, error: showError, info: showInfo } = useToast();
  const chartTheme = useChartTheme();
  const toastRef = useRef({ showSuccess, showError, showInfo });
  useEffect(() => {
    toastRef.current = { showSuccess, showError, showInfo };
  }, [showSuccess, showError, showInfo]);

  const [devices, setDevices] = useState<Device[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [stats, setStats] = useState<any>({
    avg_network_latency: 0.0,
    scans_per_hour: 0,
    total_packets_count: 0,
    active_alerts_count: 0,
    avg_device_uptime: 0.0
  });

  const [simStatus, setSimStatus] = useState<string>("Stopped");
  const [multiplier, setMultiplier] = useState<number>(1.0);
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [replaySessionId, setReplaySessionId] = useState<number>(101);

  // Active WebSocket status
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [liveEvents, setLiveEvents] = useState<any[]>([]);

  // Telemetry logs for charting
  const [telemetryHistory, setTelemetryHistory] = useState<any[]>([]);

  const [loading, setLoading] = useState<boolean>(true);
  const [selectedDevice, setSelectedDevice] = useState<Device | null>(null);

  // Device diagnostics states
  const [gpioPin, setGpioPin] = useState<number>(2);
  const [gpioValue, setGpioValue] = useState<number>(1);
  const [rfidEventType, setRfidEventType] = useState<string>("ENTRY");
  const [actionLoading, setActionLoading] = useState<boolean>(false);

  const isStaff = user?.role === 'staff';
  const socketRef = useRef<WebSocket | null>(null);

  // 1. Fetch historical / static logs
  const fetchData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      // Bootstrap first if needed
      await api.iot.listDevices();
      
      const [deviceList, activeAlerts, simStats, telemetryData] = await Promise.all([
        api.iot.listDevices(),
        api.iot.getAlerts(false),
        api.iot.getStatistics(),
        api.iot.getTelemetry(40)
      ]);

      setDevices(deviceList || []);
      setAlerts(activeAlerts || []);
      setStats(simStats || {});
      
      // Update Simulation states
      const sessionStatus = await api.iot.getSimulationStatus();
      setSimStatus(sessionStatus.status);
      setMultiplier(sessionStatus.frequency_multiplier);
      setIsRecording(sessionStatus.is_recording);

      // Structure telemetry data for charts
      if (telemetryData) {
        const formatted = telemetryData.reverse().map((t: any) => ({
          time: new Date(t.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          type: t.sensor_type,
          value: t.value,
          device: t.device_id
        }));
        
        // Group by time
        const groupedMap: { [key: string]: any } = {};
        formatted.forEach((item: any) => {
          if (!groupedMap[item.time]) {
            groupedMap[item.time] = { time: item.time };
          }
          if (item.type === "TEMPERATURE") {
            if (item.device.includes("COLD")) {
              groupedMap[item.time].cold_temp = item.value;
            } else {
              groupedMap[item.time].gen_temp = item.value;
            }
          } else if (item.type === "WEIGHT") {
            groupedMap[item.time].weight = item.value;
          } else if (item.type === "HUMIDITY") {
            groupedMap[item.time].humidity = item.value;
          }
        });
        setTelemetryHistory(Object.values(groupedMap).slice(-20));
      }
    } catch (err: any) {
      console.warn(err.message || err);
      toastRef.current.showError("Could not retrieve IoT nodes. Check if backend is active.");
    } finally {
      setLoading(false);
    }
  }, []);

  // 2. Connect to real-time WebSockets
  const connectWebSocket = useCallback(async function connect(signal: AbortSignal) {
    if (signal.aborted) return;
    if (socketRef.current) {
      socketRef.current.onclose = null;
      socketRef.current.onerror = null;
      socketRef.current.close();
    }

    const retry = () => {
      if (signal.aborted) return;
      setWsConnected(false);
      setTimeout(() => void connect(signal), 5000);
    };
    let socket: WebSocket;
    try {
      socket = await openWarehouseSocket('iot', signal);
    } catch {
      retry();
      return;
    }
    if (signal.aborted) {
      socket.close();
      return;
    }
    socketRef.current = socket;

    socket.onopen = () => {
      setWsConnected(true);
      logger_info("WebSocket connection established.");
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.event_type) {
          // Append to live event feed
          setLiveEvents((prev: any[]) => [
            {
              id: Date.now() + Math.random(),
              type: data.event_type,
              payload: data.payload,
              time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
            },
            ...prev
          ].slice(0, 100)); // Cap live console at 100 logs

          // Process real-time updates to device states and stats
          if (data.event_type === "SENSOR_READING") {
            const reading = data.payload;
            
            // Inject reading into telemetry chart
            const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
            setTelemetryHistory((prev: any[]) => {
              const last = prev[prev.length - 1] || { time: timestamp };
              const updated = { ...last };
              if (reading.sensor_type === "TEMPERATURE") {
                if (reading.device_id.includes("COLD")) {
                  updated.cold_temp = reading.value;
                } else {
                  updated.gen_temp = reading.value;
                }
              } else if (reading.sensor_type === "WEIGHT") {
                updated.weight = reading.value;
              } else if (reading.sensor_type === "HUMIDITY") {
                updated.humidity = reading.value;
              }

              if (last.time === timestamp) {
                return [...prev.slice(0, -1), updated];
              } else {
                return [...prev, { time: timestamp, ...updated }].slice(-20);
              }
            });

            // Update device heartbeat
            setDevices(prev => prev.map(d => {
              if (d.device_id === reading.device_id) {
                return { ...d, status: "Online", last_communication: new Date().toISOString() };
              }
              return d;
            }));
          }

          if (data.event_type === "ALERT") {
            const alertPayload = data.payload;
            const newAlert: Alert = {
              id: Date.now(),
              device_id: alertPayload.device_id,
              alert_type: alertPayload.alert_type,
              severity: alertPayload.severity,
              description: alertPayload.description,
              resolved: false,
              created_at: alertPayload.timestamp || new Date().toISOString()
            };
            setAlerts(prev => [newAlert, ...prev]);
            toastRef.current.showInfo(`🚨 ALERT: ${alertPayload.description}`);
            
            // Update device status if offline alert
            if (alertPayload.alert_type === "OFFLINE") {
              setDevices(prev => prev.map(d => {
                if (d.device_id === alertPayload.device_id) {
                  return { ...d, status: "Offline" };
                }
                return d;
              }));
            }
          }

          if (data.event_type === "RFID_SCAN") {
            // Update scans per hour statistic
            setStats((prev: any) => ({ ...prev, scans_per_hour: (prev.scans_per_hour || 0) + 1 }));
          }
        }
      } catch (err) {
        console.warn("Error parsing websocket message: ", err);
      }
    };

    socket.onclose = retry;

    socket.onerror = (err) => {
      console.warn("WebSocket error:", err);
      socket.close();
    };
  }, []);

  function logger_info(msg: string) {
    console.log(`[IoT WS] ${msg}`);
  }

  useEffect(() => {
    const controller = new AbortController();
    fetchData();
    void connectWebSocket(controller.signal);

    return () => {
      controller.abort();
      if (socketRef.current) {
        socketRef.current.onclose = null;
        socketRef.current.onerror = null;
        socketRef.current.close();
      }
    };
  }, [fetchData, connectWebSocket]);

  // Periodic poll to refresh statistics & active warnings list
  useEffect(() => {
    const timer = setInterval(() => {
      fetchData(true);
    }, 10000); // Poll every 10 seconds silently
    return () => clearInterval(timer);
  }, [fetchData]);

  // 3. Control API Triggers
  const handleStartSimulation = async () => {
    if (isStaff) {
      showError("Staff cannot start simulation.");
      return;
    }
    try {
      await api.iot.startSimulation();
      setSimStatus("Running");
      showSuccess("Background IoT simulation engine is now active.");
    } catch (err: any) {
      showError(err.message || "Failed to start simulation.");
    }
  };

  const handlePauseSimulation = async () => {
    if (isStaff) return;
    try {
      await api.iot.pauseSimulation();
      setSimStatus("Paused");
      showInfo("Simulation paused.");
    } catch (err: any) {
      showError(err.message);
    }
  };

  const handleStopSimulation = async () => {
    if (isStaff) return;
    try {
      await api.iot.stopSimulation();
      setSimStatus("Stopped");
      showInfo("Simulation stopped.");
    } catch (err: any) {
      showError(err.message);
    }
  };

  const handleSpeedChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    if (isStaff) return;
    const value = parseFloat(e.target.value);
    try {
      await api.iot.changeSimulationSpeed(value);
      setMultiplier(value);
      showSuccess(`Simulation frequency set to ${value}x speed.`);
    } catch (err: any) {
      showError(err.message);
    }
  };

  // Replay
  const handleToggleRecording = async () => {
    if (isStaff) return;
    try {
      if (isRecording) {
        await api.iot.stopReplayRecording();
        setIsRecording(false);
        showSuccess("Simulation event timeline recording stopped.");
      } else {
        await api.iot.startReplayRecording(replaySessionId);
        setIsRecording(true);
        showSuccess(`Recording events to Session ID: ${replaySessionId}`);
      }
    } catch (err: any) {
      showError(err.message);
    }
  };

  const handleTriggerReplay = async () => {
    try {
      showInfo(`Playing back session ${replaySessionId}...`);
      await api.iot.playSession(replaySessionId);
      showSuccess(`Cron timeline replay initiated.`);
    } catch (err: any) {
      showError(err.message || "Replay session failed. Event log may be empty.");
    }
  };

  const handleStopReplay = async () => {
    try {
      await api.iot.stopPlayback();
      showInfo(`Event replay halted.`);
    } catch (err: any) {
      showError(err.message);
    }
  };

  const handleResolveAlert = async (id: number) => {
    if (isStaff) return;
    try {
      await api.iot.resolveAlert(id);
      setAlerts(prev => prev.filter(a => a.id !== id));
      showSuccess("Alert marked as resolved.");
      // Refresh stats
      const freshStats = await api.iot.getStatistics();
      setStats(freshStats);
    } catch (err: any) {
      showError(err.message);
    }
  };

  // Device actions
  const handleExecuteAction = async (device: Device, actionType: string) => {
    if (isStaff && actionType !== "ping") {
      showError("Staff accounts are limited to read-only diagnostics.");
      return;
    }
    
    setActionLoading(true);
    showInfo(`Transmitting ${actionType} command to ${device.device_id}...`);
    try {
      let payload: any = { action_type: actionType };
      if (actionType === "write_gpio") {
        payload.pin = gpioPin;
        payload.pin_value = gpioValue;
      } else if (actionType === "scan_rfid") {
        payload.event_type = rfidEventType;
      }
      
      const res = await api.iot.executeDeviceAction(device.device_id, payload);
      showSuccess(`Command successful!`);
      
      // If RFID, append to live event feed manually (the backend already publishes, but this confirms)
      if (actionType === "scan_rfid" && res.scan_result) {
        showSuccess(`RFID tag scanned: UID ${res.scan_result.rfid_uid}`);
      } else if (actionType === "read_dht") {
        showSuccess(`Current Values - Temp: ${res.temperature}°C, Humid: ${res.humidity}%`);
      } else if (actionType === "read_weight") {
        showSuccess(`Current Weight: ${res.weight} kg`);
      } else if (actionType === "capture_cam" && res.capture_result) {
        const audit = res.capture_result;
        showSuccess(`ESP32-CAM Scanned! Barcodes: ${audit.barcode_scans.length}, OCR lines: ${audit.ocr_scans.length}. Mismatch: ${audit.audit_mismatch ? "Yes" : "No"}`);
      }
      
      await fetchData(true);
    } catch (err: any) {
      showError(err.message || "Device failed to respond to command.");
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      
      {/* 1. Header with simulation control */}
      <div className="flex flex-col md:flex-row gap-4 items-start md:items-center justify-between border-b border-[var(--border-app)] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <Radio className="text-[var(--primary-purple)] animate-pulse" size={24} />
            <h2 className="text-xl font-bold tracking-tight text-[var(--text-primary)]">IoT Simulation Command Center</h2>
          </div>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Real-time physical-ready IoT hardware abstraction layer (HAL) dashboard.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 bg-[var(--bg-card)] p-2 border border-[var(--border-app)] rounded-xl shadow-xs">
          <div className="flex items-center gap-2.5 border-r border-[var(--border-app)] pr-3 mr-1">
            <div className="flex flex-col items-end">
              <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase">Simulation Session</span>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className={`h-2 w-2 rounded-full ${
                  simStatus === "Running" ? "bg-[var(--state-success)] animate-pulse" : 
                  simStatus === "Paused" ? "bg-[var(--state-warning)]" : "bg-[var(--state-error)]"
                }`}></span>
                <span className="text-xs font-bold text-[var(--text-primary)] capitalize">{simStatus}</span>
              </div>
            </div>
            {!isStaff && (
              <div className="flex items-center gap-1 ml-2">
                {simStatus !== "Running" ? (
                  <button onClick={handleStartSimulation} title="Resume Simulation" className="p-1.5 bg-[var(--state-success-bg)] hover:opacity-85 text-[var(--state-success)] border border-[var(--state-success-border)] rounded cursor-pointer">
                    <Play size={12} />
                  </button>
                ) : (
                  <button onClick={handlePauseSimulation} title="Pause Simulation" className="p-1.5 bg-[var(--state-warning-bg)] hover:opacity-85 text-[var(--state-warning)] border border-[var(--state-warning-border)] rounded cursor-pointer">
                    <Pause size={12} />
                  </button>
                )}
                <button onClick={handleStopSimulation} title="Stop Simulation" className="p-1.5 bg-[var(--state-error-bg)] hover:opacity-85 text-[var(--state-error)] border border-[var(--state-error-border)] rounded cursor-pointer">
                  <Square size={12} />
                </button>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2 pr-3 mr-1 border-r border-[var(--border-app)]">
            <div className="flex flex-col">
              <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase">Simulation Speed</span>
              <select 
                value={multiplier} 
                onChange={handleSpeedChange}
                disabled={isStaff}
                className="bg-transparent text-xs text-[var(--text-primary)] border-0 outline-0 p-0 font-bold cursor-pointer"
              >
                <option value={1.0} className="bg-[var(--bg-dropdown)] text-[var(--text-primary)]">1x (Normal)</option>
                <option value={2.0} className="bg-[var(--bg-dropdown)] text-[var(--text-primary)]">2x (Fast)</option>
                <option value={5.0} className="bg-[var(--bg-dropdown)] text-[var(--text-primary)]">5x (Turbo)</option>
                <option value={10.0} className="bg-[var(--bg-dropdown)] text-[var(--text-primary)]">10x (Extreme)</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex flex-col">
              <span className="text-[10px] text-[var(--text-muted)] font-bold">Timeline Recorder</span>
              <div className="flex items-center gap-1.5 mt-0.5">
                <input 
                  type="number"
                  value={replaySessionId}
                  onChange={(e) => setReplaySessionId(parseInt(e.target.value))}
                  className="bg-[var(--bg-input)] border border-[var(--border-app)] rounded w-10 text-[10px] text-center text-[var(--text-primary)] outline-0 py-0.5"
                  title="Session ID"
                />
                {!isStaff && (
                  <button 
                    onClick={handleToggleRecording}
                    title={isRecording ? "Stop Recording" : "Record Session"} 
                    className={`p-1 rounded cursor-pointer border ${
                      isRecording 
                        ? "bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)] animate-pulse" 
                        : "bg-[var(--bg-surface-elevated)] border-[var(--border-app)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                    }`}
                  >
                    <Activity size={10} />
                  </button>
                )}
                <button 
                  onClick={handleTriggerReplay}
                  title="Play Session Replay"
                  className="p-1 bg-[var(--primary-purple-subtle)] hover:opacity-85 text-[var(--primary-purple)] border border-[var(--border-app)] rounded cursor-pointer"
                >
                  <RefreshCcw size={10} />
                </button>
                <button 
                  onClick={handleStopReplay}
                  title="Stop Playback"
                  className="p-1 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] rounded cursor-pointer"
                >
                  <Square size={10} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 2. Stats Grid Row */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <Card>
          <CardContent className="flex items-center gap-3 p-3">
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] rounded-lg text-[var(--primary-purple)]">
              <Radio size={20} />
            </div>
            <div>
              <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase">Scans / Hour</p>
              <h4 className="text-lg font-extrabold text-[var(--text-primary)] mt-0.5">{stats.scans_per_hour || 0}</h4>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-3 p-3">
            <div className="p-2.5 bg-[var(--state-success-bg)] border border-[var(--state-success-border)] rounded-lg text-[var(--state-success)]">
              <Zap size={20} />
            </div>
            <div>
              <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase">Avg Uptime</p>
              <h4 className="text-lg font-extrabold text-[var(--text-primary)] mt-0.5">{stats.avg_device_uptime ? `${stats.avg_device_uptime.toFixed(1)}h` : '0.0h'}</h4>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-3 p-3">
            <div className="p-2.5 bg-[var(--state-info-bg)] border border-[var(--state-info-border)] rounded-lg text-[var(--state-info)]">
              <Activity size={20} />
            </div>
            <div>
              <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase">Network Latency</p>
              <h4 className="text-lg font-extrabold text-[var(--text-primary)] mt-0.5">{stats.avg_network_latency ? `${stats.avg_network_latency.toFixed(1)}ms` : '5.0ms'}</h4>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center gap-3 p-3">
            <div className="p-2.5 bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] rounded-lg text-[var(--state-warning)]">
              <HardDrive size={20} />
            </div>
            <div>
              <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase">Packets Exchanged</p>
              <h4 className="text-lg font-extrabold text-[var(--text-primary)] mt-0.5">{stats.total_packets_count ? stats.total_packets_count.toLocaleString() : '0'}</h4>
            </div>
          </CardContent>
        </Card>

        <Card className="col-span-2 md:col-span-1">
          <CardContent className="flex items-center gap-3 p-3">
            <div className={`p-2.5 rounded-lg border ${
              alerts.length > 0 
                ? "bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)] animate-pulse" 
                : "bg-[var(--bg-surface-elevated)] border-[var(--border-app)] text-[var(--text-muted)]"
            }`}>
              <Bell size={20} />
            </div>
            <div>
              <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase">Active Warnings</p>
              <h4 className={`text-lg font-extrabold mt-0.5 ${alerts.length > 0 ? 'text-[var(--state-error)]' : 'text-[var(--text-primary)]'}`}>{alerts.length}</h4>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 3. Main Split Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* LEFT COLUMN: Registered Devices Status Fleet */}
        <div className="lg:col-span-7 space-y-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle><Cpu size={14} className="text-[var(--primary-purple)]" /> Active Hardware Device Fleet</CardTitle>
                <p className="text-[10px] text-[var(--text-secondary)] mt-0.5">Control individual ESP32s, RFID readers, load cells, and CAM microcontrollers.</p>
              </div>
              <Button onClick={() => fetchData()} variant="outline" className="h-7 px-2">
                <RefreshCw size={12} className={loading ? "animate-spin" : ""} />
              </Button>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="py-20 flex justify-center">
                  <div className="h-6 w-6 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {devices.map((device) => {
                    const isOnline = device.status === "Online";
                    return (
                      <div 
                        key={device.device_id}
                        onClick={() => setSelectedDevice(device)}
                        className={`p-3 rounded-lg border text-left cursor-pointer transition-all ${
                          selectedDevice?.device_id === device.device_id
                            ? "bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)] shadow-xs"
                            : "bg-[var(--bg-surface-elevated)] border-[var(--border-app)] hover:bg-[var(--bg-hover)]"
                        }`}
                      >
                        <div className="flex items-start justify-between">
                          <div>
                            <span className="text-[9px] font-bold text-[var(--text-muted)] uppercase tracking-widest">{device.device_type}</span>
                            <h4 className="text-xs font-bold text-[var(--text-primary)] mt-0.5 truncate max-w-[160px]">{device.device_name}</h4>
                          </div>
                          <Badge variant={isOnline ? "success" : "destructive"}>
                            {device.status}
                          </Badge>
                        </div>

                        <div className="grid grid-cols-2 gap-y-1.5 mt-3 text-[10px] text-[var(--text-secondary)]">
                          <div>ID: <span className="font-bold text-[var(--text-primary)]">{device.device_id}</span></div>
                          <div className="text-right">Zone: <span className="text-[var(--text-primary)] font-medium">{device.warehouse_zone || 'Global'}</span></div>
                          <div>IP: <span className="text-[var(--text-muted)]">{device.ip_address}</span></div>
                          {device.rack_code && <div className="text-right">Rack: <span className="text-[var(--primary-purple)] font-bold">{device.rack_code}</span></div>}
                        </div>

                        {/* Battery, RSSI footer bar */}
                        <div className="flex items-center justify-between border-t border-[var(--border-subtle)] pt-2 mt-2 text-[9px] text-[var(--text-muted)]">
                          <div className="flex items-center gap-1">
                            <Battery size={12} className={device.battery_level < 20 ? "text-[var(--state-error)]" : "text-[var(--state-success)]"} />
                            <span className={device.battery_level < 20 ? "text-[var(--state-error)] font-bold" : "text-[var(--text-secondary)]"}>{device.battery_level.toFixed(0)}%</span>
                          </div>
                          <div className="flex items-center gap-1">
                            <Wifi size={12} className={device.signal_strength < -75 ? "text-[var(--state-warning)]" : "text-[var(--primary-purple)]"} />
                            <span>{device.signal_strength} dBm</span>
                          </div>
                          <div>Err: <span className={device.error_count > 0 ? "text-[var(--state-error)] font-bold" : ""}>{device.error_count}</span></div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          {/* DEVICE ACTIONS AND TELEMETRY DIRECT CONTROL BLOCK */}
          {selectedDevice && (
            <Card className="border-[var(--primary-purple)]/40 bg-[var(--bg-card)]">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle><Settings size={14} className="text-[var(--primary-purple)]" /> Device controller: {selectedDevice.device_id}</CardTitle>
                    <p className="text-[10px] text-[var(--primary-purple)] mt-0.5">{selectedDevice.device_name} ({selectedDevice.device_type})</p>
                  </div>
                  <Badge variant={selectedDevice.status === "Online" ? "success" : "destructive"}>
                    {selectedDevice.status}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {selectedDevice.status !== "Online" ? (
                  <div className="p-3 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] rounded-lg text-center text-xs text-[var(--state-error)]">
                    ⚠️ Device is offline. Direct action controls are blocked. Test a diagnostic ping to retry connection.
                  </div>
                ) : null}

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {/* Ping & basic diagnostic */}
                  <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-lg border border-[var(--border-app)] space-y-2">
                    <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">Device Health</h5>
                    <p className="text-[10px] text-[var(--text-muted)]">Triggers an active connection probe to verify socket binding and latency.</p>
                    <div className="pt-1 flex gap-2">
                      <Button 
                        onClick={() => handleExecuteAction(selectedDevice, "ping")}
                        disabled={actionLoading}
                        variant="outline"
                        className="w-full h-8"
                      >
                        Ping Probe
                      </Button>
                      
                      {selectedDevice.device_type === "DHT22" && (
                        <Button 
                          onClick={() => handleExecuteAction(selectedDevice, "read_dht")}
                          disabled={actionLoading || selectedDevice.status !== "Online"}
                          variant="purple"
                          className="w-full h-8"
                        >
                          Read Temp
                        </Button>
                      )}
                      {selectedDevice.device_type === "LOAD_CELL" && (
                        <Button 
                          onClick={() => handleExecuteAction(selectedDevice, "read_weight")}
                          disabled={actionLoading || selectedDevice.status !== "Online"}
                          variant="purple"
                          className="w-full h-8"
                        >
                          Read Weight
                        </Button>
                      )}
                    </div>
                  </div>

                  {/* ESP32 Camera / RFID Audit */}
                  {selectedDevice.device_type === "RFID_READER" && (
                    <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-lg border border-[var(--border-app)] space-y-2">
                      <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">RFID Test Scan</h5>
                      <div className="space-y-1.5">
                        <label className="text-[9px] text-[var(--text-muted)]">Scan Direction</label>
                        <select 
                          value={rfidEventType} 
                          onChange={(e) => setRfidEventType(e.target.value)}
                          className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded px-2 py-1 text-xs text-[var(--text-primary)]"
                        >
                          <option value="ENTRY">ENTRY (Check In)</option>
                          <option value="EXIT">EXIT (Check Out)</option>
                        </select>
                      </div>
                      <Button 
                        onClick={() => handleExecuteAction(selectedDevice, "scan_rfid")}
                        disabled={actionLoading || selectedDevice.status !== "Online"}
                        className="w-full h-8 mt-1"
                      >
                        Trigger RFID
                      </Button>
                    </div>
                  )}

                  {selectedDevice.device_type === "ESP32_CAM" && (
                    <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-lg border border-[var(--border-app)] space-y-2">
                      <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">Camera Audit</h5>
                      <p className="text-[10px] text-[var(--text-muted)]">Captures a simulated shelf frame and decodes barcodes + OCR text.</p>
                      <Button 
                        onClick={() => handleExecuteAction(selectedDevice, "capture_cam")}
                        disabled={actionLoading || selectedDevice.status !== "Online"}
                        variant="purple"
                        className="w-full h-8 mt-1"
                      >
                        <Camera size={12} /> Scan Shelf
                      </Button>
                    </div>
                  )}

                  {/* General GPIO controller */}
                  {selectedDevice.device_type === "ESP32" && (
                    <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-lg border border-[var(--border-app)] space-y-2 col-span-2">
                      <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">GPIO Digital Output Write</h5>
                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <label className="text-[9px] text-[var(--text-muted)] block mb-1">Pin (GPIO)</label>
                          <input 
                            type="number" 
                            min={0} 
                            max={39}
                            value={gpioPin}
                            onChange={(e) => setGpioPin(parseInt(e.target.value))}
                            className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded px-2 py-1 text-xs text-[var(--text-primary)]"
                          />
                        </div>
                        <div>
                          <label className="text-[9px] text-[var(--text-muted)] block mb-1">State</label>
                          <select 
                            value={gpioValue}
                            onChange={(e) => setGpioValue(parseInt(e.target.value))}
                            className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded px-2 py-1 text-xs text-[var(--text-primary)]"
                          >
                            <option value={1}>1 (HIGH - On)</option>
                            <option value={0}>0 (LOW - Off)</option>
                          </select>
                        </div>
                      </div>
                      <Button 
                        onClick={() => handleExecuteAction(selectedDevice, "write_gpio")}
                        disabled={actionLoading || selectedDevice.status !== "Online"}
                        className="w-full h-8 mt-1"
                      >
                        Transmit Write Command
                      </Button>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )}

          {/* HISTORICAL TELEMETRY PLOTS */}
          <Card>
            <CardHeader>
              <CardTitle><Activity size={14} className="text-[var(--primary-purple)]" /> Live Hardware Telemetry Logs</CardTitle>
            </CardHeader>
            <CardContent>
              {telemetryHistory.length === 0 ? (
                <div className="py-20 text-center text-xs text-[var(--text-muted)]">
                  Waiting for environmental readings from simulation threads...
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Temperatures */}
                  <div>
                    <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-2">Zone Temperatures (°C)</h5>
                    <div className="h-44">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={telemetryHistory}>
                          <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                          <XAxis dataKey="time" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                          <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                          <RechartsTooltip contentStyle={chartTheme.tooltipStyle} itemStyle={chartTheme.tooltipItemStyle} labelStyle={chartTheme.tooltipLabelStyle} />
                          <Legend wrapperStyle={chartTheme.legendStyle} />
                          <Line type="monotone" name="Cold Zone" dataKey="cold_temp" stroke={chartTheme.colors[1]} strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                          <Line type="monotone" name="General Zone" dataKey="gen_temp" stroke={chartTheme.colors[4]} strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Load cell weight */}
                  <div>
                    <h5 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-2">Rack Weights (kg)</h5>
                    <div className="h-44">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={telemetryHistory}>
                          <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                          <XAxis dataKey="time" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                          <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                          <RechartsTooltip contentStyle={chartTheme.tooltipStyle} itemStyle={chartTheme.tooltipItemStyle} labelStyle={chartTheme.tooltipLabelStyle} />
                          <Legend wrapperStyle={chartTheme.legendStyle} />
                          <Area type="monotone" name="Weigh-Scale Shelf" dataKey="weight" stroke={chartTheme.colors[0]} fill="rgba(118, 82, 232, 0.14)" strokeWidth={2} />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* RIGHT COLUMN: Real-Time Event Feed & active alerts */}
        <div className="lg:col-span-5 space-y-6">
          
          {/* Active alerts warnings panel */}
          <Card>
            <CardHeader>
              <CardTitle className="text-[var(--state-error)]"><AlertTriangle size={14} className="text-[var(--state-error)]" /> Active Hardware Alerts</CardTitle>
            </CardHeader>
            <CardContent>
              {alerts.length === 0 ? (
                <div className="py-6 text-center text-xs text-[var(--text-muted)] flex flex-col items-center gap-2">
                  <CheckCircle className="text-[var(--state-success)]" size={24} />
                  <span>All IoT components are running normally within parameters.</span>
                </div>
              ) : (
                <div className="space-y-3">
                  {alerts.map((alert) => (
                    <div key={alert.id} className="p-3 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] rounded-lg flex flex-col gap-2">
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-1.5">
                          <span className={`h-2.5 w-2.5 rounded-full ${alert.severity === 'Critical' ? 'bg-[var(--state-error)] animate-ping' : 'bg-[var(--state-warning)]'}`}></span>
                          <span className="text-xs font-bold text-[var(--text-primary)] uppercase">{alert.alert_type}</span>
                        </div>
                        <Badge variant="destructive">{alert.severity}</Badge>
                      </div>
                      
                      <p className="text-xs text-[var(--text-primary)]">{alert.description}</p>
                      
                      <div className="flex items-center justify-between border-t border-[var(--state-error-border)]/40 pt-2 text-[10px] text-[var(--text-secondary)] mt-1">
                        <span>Device: <span className="text-[var(--text-primary)] font-bold">{alert.device_id}</span></span>
                        {!isStaff && (
                          <button 
                            onClick={() => handleResolveAlert(alert.id)}
                            className="text-[var(--state-success)] hover:opacity-80 font-extrabold cursor-pointer uppercase text-[10px]"
                          >
                            Resolve Alert
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* LIVE WEBSOCKET LOG FEED PLAYER */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle><Layers size={14} className="text-[var(--primary-purple)]" /> Real-Time Event Pipeline Stream</CardTitle>
                <p className="text-[10px] text-[var(--text-secondary)] mt-0.5">Live events broadcasted over the Event Bus.</p>
              </div>
              <Badge variant={wsConnected ? "success" : "destructive"} className="h-max">
                {wsConnected ? "WS Live" : "Offline"}
              </Badge>
            </CardHeader>
            <CardContent>
              <div className="h-[432px] overflow-y-auto bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-lg p-3 font-mono text-[10px] space-y-3.5 scrollbar-thin">
                {liveEvents.length === 0 ? (
                  <div className="h-full flex items-center justify-center text-[var(--text-muted)] text-center flex-col gap-2">
                    <Radio className="opacity-50 animate-pulse" size={24} />
                    <span>Awaiting live sensor heartbeats or scans from simulator loops...</span>
                  </div>
                ) : (
                  liveEvents.map((evt) => {
                    const isAlert = evt.type === "ALERT";
                    const isRfid = evt.type === "RFID_SCAN";
                    const isCam = evt.type === "CAMERA_SCAN";
                    const isReading = evt.type === "SENSOR_READING";

                    let cardColor = "border-[var(--border-app)] bg-[var(--bg-card)]";
                    let iconColor = "text-[var(--text-secondary)]";
                    if (isAlert) {
                      cardColor = "border-[var(--state-error-border)] bg-[var(--state-error-bg)]";
                      iconColor = "text-[var(--state-error)]";
                    } else if (isRfid) {
                      cardColor = "border-[var(--state-success-border)] bg-[var(--state-success-bg)]";
                      iconColor = "text-[var(--state-success)]";
                    } else if (isCam) {
                      cardColor = "border-[var(--primary-purple)]/30 bg-[var(--primary-purple-subtle)]";
                      iconColor = "text-[var(--primary-purple)]";
                    } else if (isReading) {
                      cardColor = "border-[var(--state-info-border)] bg-[var(--state-info-bg)]";
                      iconColor = "text-[var(--state-info)]";
                    }

                    return (
                      <div key={evt.id} className={`p-2.5 rounded border text-left flex gap-2.5 transition-all ${cardColor}`}>
                        <div className={`mt-0.5 shrink-0 ${iconColor}`}>
                          {isAlert && <AlertTriangle size={14} />}
                          {isRfid && <Shield size={14} />}
                          {isCam && <Camera size={14} />}
                          {isReading && <Activity size={14} />}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between text-[9px] text-[var(--text-muted)] mb-1">
                            <span className="font-bold text-[var(--text-primary)] uppercase">{evt.type}</span>
                            <span>{evt.time}</span>
                          </div>
                          
                          {isReading && (
                            <p className="text-[var(--text-secondary)]">
                              Reading from <span className="text-[var(--text-primary)] font-bold">{evt.payload.device_id}</span>:{" "}
                              <span className="text-[var(--state-info)] font-bold">{evt.payload.value} {evt.payload.unit}</span> ({evt.payload.sensor_type})
                            </p>
                          )}

                          {isAlert && (
                            <p className="text-[var(--text-primary)]">
                              <span className="text-[var(--state-error)] font-extrabold uppercase">[{evt.payload.alert_type}]</span> {evt.payload.description}
                            </p>
                          )}

                          {isRfid && (
                            <p className="text-[var(--text-secondary)]">
                              Reader <span className="text-[var(--text-primary)] font-bold">{evt.payload.device_id}</span> scanned Tag{" "}
                              <span className="text-[var(--state-success)] font-bold">{evt.payload.rfid_uid}</span> ({evt.payload.product_name}) -{" "}
                              <span className="font-extrabold uppercase text-[var(--text-primary)]">{evt.payload.event_type}</span> at Rack {evt.payload.rack_code}
                            </p>
                          )}

                          {isCam && (
                            <div className="space-y-1 text-[var(--text-secondary)]">
                              <p>
                                Camera <span className="text-[var(--text-primary)] font-bold">{evt.payload.device_id}</span> shelf scan complete for{" "}
                                <span className="text-[var(--primary-purple)] font-bold">{evt.payload.rack_code}</span>.
                              </p>
                              <div className="bg-[var(--bg-card)] p-1.5 rounded border border-[var(--border-subtle)] text-[9px] space-y-1 text-[var(--text-secondary)]">
                                <div>Detections: {evt.payload.detections.length > 0 ? evt.payload.detections.map((d: any) => `${d.name} (${d.detected_qty} units)`).join(', ') : 'None'}</div>
                                {evt.payload.audit_mismatch && (
                                  <div className="text-[var(--state-error)] font-semibold">⚠️ Audit Alert: {evt.payload.audit_details}</div>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
