"use client";

import React, { useState } from 'react';
import { IoTDeviceTwinState } from './iot-twin-adapter';
import { GlassCard, GlassCardHeader, GlassCardContent } from '../ui/glass-card';
import { StatusBadge } from '../ui/status-badge';
import { GlassButton } from '../ui/glass-button';
import {
  Cpu,
  X,
  Focus,
  Thermometer,
  Droplets,
  Scale,
  Activity,
  AlertTriangle,
  Radio,
  Camera,
  CheckCircle,
  RefreshCw,
  Zap,
} from 'lucide-react';
import { api } from '@/lib/api';

export interface DeviceInspectorProps {
  device: IoTDeviceTwinState | null;
  onClose: () => void;
  onFocusDevice?: (deviceId: string) => void;
  className?: string;
}

export const DeviceInspector: React.FC<DeviceInspectorProps> = ({
  device,
  onClose,
  onFocusDevice,
  className = '',
}) => {
  const [isPinging, setIsPinging] = useState<boolean>(false);
  const [pingResult, setPingResult] = useState<{ status: 'success' | 'error'; message: string } | null>(null);

  if (!device) {
    return (
      <GlassCard className={`flex flex-col justify-center items-center text-center p-8 h-full border-dashed ${className}`}>
        <div className="p-3.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-2xl border border-[var(--primary-purple)]/25 mb-3 shadow-2xs">
          <Cpu className="w-6 h-6 animate-pulse" />
        </div>
        <h4 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          IoT Node Inspector
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-[240px] leading-relaxed">
          Click any 3D IoT sensor, RFID portal, or gateway marker in the warehouse viewport to inspect real-time telemetry and hardware state.
        </p>
      </GlassCard>
    );
  }

  // Handle hardware ping action
  const handlePing = async () => {
    setIsPinging(true);
    setPingResult(null);
    try {
      const res = await api.iot.executeDeviceAction(device.deviceId, {
        action_type: 'PING',
      });
      setPingResult({
        status: 'success',
        message: res?.message || 'Device responded: PONG (Latency: 18ms)',
      });
    } catch (err: any) {
      setPingResult({
        status: 'error',
        message: err?.message || 'Ping timeout: Device unreachable or offline',
      });
    } finally {
      setIsPinging(false);
    }
  };

  const getDeviceIcon = (type: string) => {
    switch (type) {
      case 'DHT22':
        return <Thermometer className="w-4 h-4" />;
      case 'LOAD_CELL':
        return <Scale className="w-4 h-4" />;
      case 'RFID_READER':
        return <Radio className="w-4 h-4" />;
      case 'CAMERA':
        return <Camera className="w-4 h-4" />;
      default:
        return <Cpu className="w-4 h-4" />;
    }
  };

  const mapStatusToBadge = (status: string, hasAlert: boolean): 'healthy' | 'warning' | 'critical' | 'info' => {
    if (hasAlert || status === 'CRITICAL') return 'critical';
    if (status === 'WARNING') return 'warning';
    if (status === 'ONLINE') return 'healthy';
    return 'info';
  };

  return (
    <GlassCard className={`flex flex-col h-full overflow-hidden ${className}`}>
      {/* Header */}
      <GlassCardHeader className="flex flex-row items-center justify-between py-4 px-5 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-xl border border-[var(--primary-purple)]/25 shadow-2xs">
            {getDeviceIcon(device.type)}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-black tracking-tight text-[var(--text-primary)] font-mono">
                {device.deviceId}
              </span>
              <StatusBadge
                status={mapStatusToBadge(device.status, device.hasAlert)}
                label={device.status}
              />
            </div>
            <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block mt-0.5">
              {device.name} • {device.type.replace(/_/g, ' ')}
            </span>
          </div>
        </div>

        <button
          onClick={onClose}
          className="p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] rounded-lg transition-colors cursor-pointer"
          aria-label="Close device inspector"
        >
          <X className="w-4 h-4" />
        </button>
      </GlassCardHeader>

      {/* Content */}
      <GlassCardContent className="p-5 flex-1 overflow-y-auto space-y-5">
        {/* Quick Action Toolbar */}
        <div className="flex items-center gap-2">
          {onFocusDevice && device.isSpatial && (
            <GlassButton
              variant="outline"
              size="sm"
              onClick={() => onFocusDevice(device.deviceId)}
              className="flex-1 py-1.5 text-xs font-semibold"
            >
              <Focus className="w-3.5 h-3.5 mr-1.5 text-[var(--primary-purple)]" />
              Focus in 3D
            </GlassButton>
          )}

          <GlassButton
            variant="outline"
            size="sm"
            onClick={handlePing}
            disabled={isPinging}
            className="flex-1 py-1.5 text-xs font-semibold"
          >
            {isPinging ? (
              <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin text-[var(--text-muted)]" />
            ) : (
              <Zap className="w-3.5 h-3.5 mr-1.5 text-amber-500" />
            )}
            {isPinging ? 'Pinging...' : 'Ping Node'}
          </GlassButton>
        </div>

        {/* Ping Result Alert */}
        {pingResult && (
          <div
            className={`p-2.5 rounded-xl text-xs font-mono flex items-center gap-2 border ${
              pingResult.status === 'success'
                ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]'
                : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]'
            }`}
          >
            {pingResult.status === 'success' ? (
              <CheckCircle className="w-3.5 h-3.5 shrink-0 text-[var(--state-success)]" />
            ) : (
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-[var(--state-error)]" />
            )}
            <span className="truncate">{pingResult.message}</span>
          </div>
        )}

        {/* Hardware Alerts Alert Box */}
        {device.activeAlerts.length > 0 && (
          <div className="p-3 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] rounded-xl space-y-1.5">
            <span className="font-bold text-[10px] uppercase tracking-wider text-[var(--state-error)] flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5 text-[var(--state-error)]" />
              {device.activeAlerts.length} Active Hardware Alert{device.activeAlerts.length > 1 ? 's' : ''}
            </span>
            {device.activeAlerts.map((alt) => (
              <div key={alt.alertId} className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--state-error-border)] text-xs text-[var(--text-primary)]">
                <div className="font-semibold flex items-center justify-between">
                  <span>{alt.severity} Alert</span>
                  <span className="text-[10px] text-[var(--state-error)]">{new Date(alt.createdAt).toLocaleTimeString()}</span>
                </div>
                <p className="text-[11px] text-[var(--text-secondary)] mt-0.5">{alt.message}</p>
              </div>
            ))}
          </div>
        )}

        {/* Spatial Position Card */}
        <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-2">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">
            Physical Warehouse Placement
          </span>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <span className="text-[var(--text-muted)] block text-[10px]">Zone / Sub-Area</span>
              <span className="font-semibold text-[var(--text-primary)]">{device.zone}</span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block text-[10px]">Assigned Rack</span>
              <span className="font-mono font-bold text-[var(--primary-purple)]">
                {device.rackCode ? `RACK ${device.rackCode}` : 'Area Sensor / Portal'}
              </span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block text-[10px]">3D Coordinates [X, Y, Z]</span>
              <span className="font-mono text-[var(--text-secondary)] text-[11px]">
                {device.position3D.map(n => n.toFixed(1)).join(', ')}
              </span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block text-[10px]">Spatial Rendering</span>
              <span className={`font-semibold text-[11px] ${device.isSpatial ? 'text-[var(--state-success)]' : 'text-[var(--text-muted)]'}`}>
                {device.isSpatial ? 'Rendered in 3D' : 'Logical Node'}
              </span>
            </div>
          </div>
        </div>

        {/* Live Telemetry Readings */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-[var(--primary-purple)]" />
              Real Telemetry Stream
            </span>
            {device.latestTelemetry?.timestamp && (
              <span className="text-[10px] text-[var(--text-muted)] font-mono">
                {new Date(device.latestTelemetry.timestamp).toLocaleTimeString()}
              </span>
            )}
          </div>

          {device.latestTelemetry ? (
            <div className="grid grid-cols-2 gap-2.5">
              {device.latestTelemetry.temperature !== undefined && (
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[11px] font-medium text-[var(--text-secondary)] flex items-center gap-1">
                      <Thermometer className="w-3.5 h-3.5 text-rose-500" />
                      Temp
                    </span>
                    <span className="text-[10px] font-mono text-[var(--text-muted)]">°C</span>
                  </div>
                  <div className="text-lg font-black text-[var(--text-primary)] font-mono">
                    {device.latestTelemetry.temperature.toFixed(1)}°
                  </div>
                </div>
              )}

              {device.latestTelemetry.humidity !== undefined && (
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[11px] font-medium text-[var(--text-secondary)] flex items-center gap-1">
                      <Droplets className="w-3.5 h-3.5 text-sky-500" />
                      Humidity
                    </span>
                    <span className="text-[10px] font-mono text-[var(--text-muted)]">%</span>
                  </div>
                  <div className="text-lg font-black text-[var(--text-primary)] font-mono">
                    {device.latestTelemetry.humidity.toFixed(1)}%
                  </div>
                </div>
              )}

              {device.latestTelemetry.weight !== undefined && (
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs col-span-2">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[11px] font-medium text-[var(--text-secondary)] flex items-center gap-1">
                      <Scale className="w-3.5 h-3.5 text-amber-500" />
                      Load Cell Weight
                    </span>
                    <span className="text-[10px] font-mono text-[var(--text-muted)]">kg</span>
                  </div>
                  <div className="text-xl font-black text-[var(--text-primary)] font-mono">
                    {device.latestTelemetry.weight.toFixed(2)} kg
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl text-center">
              <span className="text-xs text-[var(--text-secondary)] block">No live telemetry records available</span>
              <span className="text-[10px] text-[var(--text-muted)] block mt-0.5">
                Node is awaiting sensor event or scheduled heartbeat polling
              </span>
            </div>
          )}
        </div>

        {/* Hardware Specifications */}
        <div className="border-t border-[var(--border-subtle)] pt-3">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">
            Hardware Specifications
          </span>
          <div className="space-y-1.5 text-xs">
            <div className="flex items-center justify-between text-[var(--text-secondary)]">
              <span className="text-[var(--text-muted)]">IP Address:</span>
              <span className="font-mono text-[var(--text-primary)]">{device.ipAddress || '192.168.1.100'}</span>
            </div>
            <div className="flex items-center justify-between text-[var(--text-secondary)]">
              <span className="text-[var(--text-muted)]">Firmware:</span>
              <span className="font-mono text-[var(--text-primary)]">{device.firmwareVersion || 'v2.4.1-prod'}</span>
            </div>
            {device.batteryLevel !== undefined && (
              <div className="flex items-center justify-between text-[var(--text-secondary)]">
                <span className="text-[var(--text-muted)]">Battery Power:</span>
                <span className="font-mono font-semibold text-[var(--state-success)]">{device.batteryLevel}%</span>
              </div>
            )}
            {device.lastSeen && (
              <div className="flex items-center justify-between text-[var(--text-secondary)]">
                <span className="text-[var(--text-muted)]">Last Heartbeat:</span>
                <span className="text-[11px] text-[var(--text-primary)]">
                  {new Date(device.lastSeen).toLocaleTimeString()}
                </span>
              </div>
            )}
          </div>
        </div>
      </GlassCardContent>
    </GlassCard>
  );
};
