"use client";

import React from 'react';
import { RFIDEventTwinState } from './iot-twin-adapter';
import { GlassCard, GlassCardHeader, GlassCardContent } from '../ui/glass-card';
import { StatusBadge } from '../ui/status-badge';
import { GlassButton } from '../ui/glass-button';
import {
  Radio,
  X,
  Play,
  ShieldCheck,
  ShieldAlert,
  ArrowRight,
  Package,
  Clock,
} from 'lucide-react';

export interface RFIDEventInspectorProps {
  event: RFIDEventTwinState | null;
  onClose: () => void;
  onReplayPath?: (event: RFIDEventTwinState) => void;
  className?: string;
}

export const RFIDEventInspector: React.FC<RFIDEventInspectorProps> = ({
  event,
  onClose,
  onReplayPath,
  className = '',
}) => {
  if (!event) {
    return (
      <GlassCard className={`flex flex-col justify-center items-center text-center p-8 h-full border-dashed ${className}`}>
        <div className="p-3.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-2xl border border-[var(--primary-purple)]/25 mb-3 shadow-2xs">
          <Radio className="w-6 h-6 animate-pulse" />
        </div>
        <h4 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          RFID Portal Event Inspector
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-[240px] leading-relaxed">
          Select an RFID telemetry event or portal scan to trace item movement trajectories, authorized handoffs, and detected anomalies in 3D.
        </p>
      </GlassCard>
    );
  }

  return (
    <GlassCard className={`flex flex-col h-full overflow-hidden ${className}`}>
      {/* Header */}
      <GlassCardHeader className="flex flex-row items-center justify-between py-4 px-5 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2.5">
          <div
            className={`p-2 rounded-xl border shadow-2xs ${
              event.isAuthorized
                ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]'
                : 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]'
            }`}
          >
            <Radio className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-black tracking-tight text-[var(--text-primary)] font-mono">
                {event.readerId}
              </span>
              <StatusBadge
                status={event.isAuthorized ? 'healthy' : 'critical'}
                label={event.isAuthorized ? 'AUTHORIZED' : 'UNAUTHORIZED'}
              />
            </div>
            <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block mt-0.5">
              RFID Tag: {event.tagUid}
            </span>
          </div>
        </div>

        <button
          onClick={onClose}
          className="p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] rounded-lg transition-colors cursor-pointer"
          aria-label="Close RFID inspector"
        >
          <X className="w-4 h-4" />
        </button>
      </GlassCardHeader>

      {/* Content */}
      <GlassCardContent className="p-5 flex-1 overflow-y-auto space-y-5">
        {/* Replay 3D Movement Path Button */}
        {onReplayPath && event.sourceCoords && event.targetCoords && (
          <GlassButton
            variant="outline"
            size="sm"
            onClick={() => onReplayPath(event)}
            className="w-full py-2 text-xs font-semibold flex items-center justify-center gap-2"
          >
            <Play className="w-3.5 h-3.5 text-[var(--primary-purple)] fill-[var(--primary-purple)]" />
            Replay 3D Spatial Trajectory
          </GlassButton>
        )}

        {/* Status Verification Card */}
        <div
          className={`p-3.5 rounded-xl border ${
            event.isAuthorized
              ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]'
              : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]'
          }`}
        >
          <div className="flex items-center gap-2 mb-1">
            {event.isAuthorized ? (
              <ShieldCheck className="w-4 h-4 shrink-0" />
            ) : (
              <ShieldAlert className="w-4 h-4 shrink-0" />
            )}
            <span className="font-bold text-xs uppercase tracking-wide">
              {event.isAuthorized ? 'Authorized Physical Transfer' : 'Security Anomaly Detected'}
            </span>
          </div>
          <p className="text-xs leading-relaxed text-[var(--text-primary)] opacity-90">
            {event.authorizationReason ||
              (event.isAuthorized
                ? 'Matched active procurement order or scheduled internal warehouse transfer.'
                : 'No approved warehouse transfer or procurement ticket registered for this product movement.')}
          </p>
        </div>

        {/* Spatial Movement Path */}
        <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-3">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">
            Movement Trajectory
          </span>

          <div className="flex items-center justify-between gap-3 text-xs">
            <div className="flex-1 bg-[var(--bg-card)] p-2.5 rounded-lg border border-[var(--border-subtle)] shadow-2xs">
              <span className="text-[10px] text-[var(--text-muted)] block font-medium">Origin Location</span>
              <span className="font-mono font-bold text-[var(--text-primary)] truncate block mt-0.5">
                {event.previousLocation || 'Receiving Bay'}
              </span>
            </div>

            <div className="shrink-0 p-1.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-full">
              <ArrowRight className="w-3.5 h-3.5" />
            </div>

            <div className="flex-1 bg-[var(--bg-card)] p-2.5 rounded-lg border border-[var(--border-subtle)] shadow-2xs">
              <span className="text-[10px] text-[var(--text-muted)] block font-medium">Destination Portal</span>
              <span className="font-mono font-bold text-[var(--primary-purple)] truncate block mt-0.5">
                {event.newLocation}
              </span>
            </div>
          </div>
        </div>

        {/* Product Details */}
        <div>
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">
            Identified SKU / Asset
          </span>
          <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-2 shadow-2xs">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Package className="w-4 h-4 text-[var(--primary-purple)]" />
                <span className="text-xs font-bold text-[var(--text-primary)]">
                  {event.productName || 'General Industrial Cargo'}
                </span>
              </div>
              {event.productId && (
                <span className="text-[10px] font-mono text-[var(--text-muted)]">ID #{event.productId}</span>
              )}
            </div>

            <div className="flex items-center justify-between text-xs border-t border-[var(--border-subtle)] pt-2 text-[var(--text-secondary)]">
              <span className="flex items-center gap-1 text-[11px]">
                <Clock className="w-3 h-3 text-[var(--text-muted)]" />
                Scan Timestamp:
              </span>
              <span className="font-mono text-[11px] text-[var(--text-primary)]">
                {new Date(event.timestamp).toLocaleTimeString()}
              </span>
            </div>
          </div>
        </div>
      </GlassCardContent>
    </GlassCard>
  );
};
