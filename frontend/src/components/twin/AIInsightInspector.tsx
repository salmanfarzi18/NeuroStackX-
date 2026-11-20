"use client";

import React from 'react';
import { AITwinFinding } from './ai-twin-adapter';
import { GlassCard, GlassCardHeader, GlassCardContent } from '../ui/glass-card';
import { StatusBadge } from '../ui/status-badge';
import { GlassButton } from '../ui/glass-button';
import {
  BrainCircuit,
  X,
  Focus,
  Activity,
  Clock,
  Layers,
  Package,
  BarChart2,
  Zap,
} from 'lucide-react';

export interface AIInsightInspectorProps {
  finding: AITwinFinding | null;
  onClose: () => void;
  onFocusFinding?: (findingId: string) => void;
  onFocusRack?: (rackCode: string) => void;
  onFocusSpatial?: (finding: AITwinFinding) => void;
  className?: string;
}

export const AIInsightInspector: React.FC<AIInsightInspectorProps> = ({
  finding,
  onClose,
  onFocusFinding,
  onFocusRack,
  className = '',
}) => {
  if (!finding) {
    return (
      <GlassCard className={`flex flex-col justify-center items-center text-center p-8 h-full border-dashed ${className}`}>
        <div className="p-3.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-2xl border border-[var(--primary-purple)]/25 mb-3 shadow-2xs">
          <BrainCircuit className="w-6 h-6 animate-pulse" />
        </div>
        <h4 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          AI & Computer Vision Inspector
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-[240px] leading-relaxed">
          Click any 3D AI beacon or select an insight from the intelligence panel to inspect real predictions, confidence scores, and spatial evidence.
        </p>
      </GlassCard>
    );
  }

  const severityStatus: "critical" | "warning" | "healthy" | "info" =
    finding.severity === 'CRITICAL' ? 'critical' :
    finding.severity === 'WARNING' ? 'warning' :
    finding.severity === 'HEALTHY' ? 'healthy' : 'info';

  const modelStatusType: "healthy" | "info" | "ai" | "warning" =
    finding.modelStatus === 'LIVE_MODEL' ? 'healthy' :
    finding.modelStatus === 'RULE_BASED' ? 'info' :
    finding.modelStatus === 'STATISTICAL' ? 'ai' : 'warning';

  return (
    <GlassCard className={`flex flex-col h-full overflow-hidden ${className}`}>
      {/* Inspector Header */}
      <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-1.5 rounded-lg bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/25 shrink-0">
            <BrainCircuit size={16} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-black text-[var(--text-primary)] truncate block">
                {finding.title}
              </span>
            </div>
            <span className="text-[10px] text-[var(--text-muted)] font-mono block">
              Source: {finding.source} • ID: {finding.id}
            </span>
          </div>
        </div>

        <button
          onClick={onClose}
          className="text-[var(--text-muted)] hover:text-[var(--text-primary)] p-1 rounded-lg hover:bg-[var(--bg-hover)] transition-colors cursor-pointer"
          title="Close Inspector"
          aria-label="Close AI Insight Inspector"
        >
          <X size={15} />
        </button>
      </GlassCardHeader>

      {/* Main Inspector Scrollable Body */}
      <GlassCardContent className="p-4 space-y-4 overflow-y-auto flex-1 text-xs">
        {/* Status & Engine Summary Bar */}
        <div className="flex items-center justify-between gap-2 flex-wrap bg-[var(--bg-surface-elevated)] p-2.5 rounded-xl border border-[var(--border-app)]">
          <div className="flex items-center gap-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">Severity:</span>
            <StatusBadge status={severityStatus} label={finding.severity} />
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">Model:</span>
            <StatusBadge status={modelStatusType} label={finding.modelStatus.replace(/_/g, ' ')} />
          </div>
        </div>

        {/* Intelligence Description & Explanation */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-1.5">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
            <Activity size={12} className="text-[var(--primary-purple)]" />
            AI Finding Summary
          </span>
          <p className="text-[var(--text-primary)] leading-relaxed font-medium">
            {finding.description}
          </p>
        </div>

        {/* Model Transparency & Confidence Card */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
            <Zap size={12} className="text-[var(--primary-purple)]" />
            Model Transparency & Accuracy
          </span>
          
          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Inference Engine</span>
              <span className="font-mono font-semibold text-[var(--text-primary)] text-[10px] block mt-0.5 truncate" title={finding.modelEngine}>
                {finding.modelEngine}
              </span>
            </div>
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Model Confidence</span>
              <span className="font-mono font-black text-[var(--primary-purple)] text-xs block mt-0.5">
                {finding.confidencePercentage}
              </span>
            </div>
          </div>
        </div>

        {/* Spatial Localization Card */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <Layers size={12} className="text-[var(--primary-purple)]" />
              Spatial Localization
            </span>
            {finding.isSpatial && (
              <span className="text-[9px] font-bold font-mono text-[var(--state-success)] bg-[var(--state-success-bg)] px-1.5 py-0.5 rounded border border-[var(--state-success-border)]">
                LOCATED
              </span>
            )}
          </div>

          <div className="flex items-center justify-between bg-[var(--bg-card)] p-2.5 rounded-lg border border-[var(--border-subtle)]">
            <div>
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Target Location</span>
              <span className="font-mono font-bold text-[var(--text-primary)] text-xs block mt-0.5">
                {finding.locationName}
              </span>
            </div>

            {finding.isSpatial && (
              <GlassButton
                variant="outline"
                size="sm"
                onClick={() => {
                  if (finding.rackCode && onFocusRack) {
                    onFocusRack(finding.rackCode);
                  } else if (onFocusFinding) {
                    onFocusFinding(finding.id);
                  }
                }}
                className="text-[11px] h-7 px-2.5 gap-1 shrink-0"
              >
                <Focus size={11} className="text-[var(--primary-purple)]" />
                <span>Focus in 3D</span>
              </GlassButton>
            )}
          </div>
        </div>

        {/* Associated Product / Asset Reference */}
        {(finding.productName || finding.sku || finding.productId !== undefined) && (
          <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <Package size={12} className="text-[var(--primary-purple)]" />
              Target Inventory Item
            </span>

            <div className="space-y-1.5 text-[11px]">
              <div className="flex justify-between items-center py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--text-secondary)]">Product Name:</span>
                <span className="font-bold text-[var(--text-primary)]">{finding.productName || 'N/A'}</span>
              </div>
              <div className="flex justify-between items-center py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--text-secondary)]">SKU Code:</span>
                <span className="font-mono font-bold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-1.5 py-0.5 rounded border border-[var(--primary-purple)]/25">
                  {finding.sku || 'N/A'}
                </span>
              </div>
              {finding.batchNumber && (
                <div className="flex justify-between items-center py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-secondary)]">Batch Number:</span>
                  <span className="font-mono text-[var(--text-primary)]">{finding.batchNumber}</span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Supporting Evidence / Telemetry Metrics */}
        {finding.supportingData && Object.keys(finding.supportingData).length > 0 && (
          <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <BarChart2 size={12} className="text-[var(--primary-purple)]" />
              Supporting Data & Metrics
            </span>

            <div className="grid grid-cols-2 gap-2 text-[11px]">
              {Object.entries(finding.supportingData).map(([key, val]) => {
                if (val === undefined || val === null) return null;
                const formattedKey = key.replace(/([A-Z])/g, ' $1').replace(/_/g, ' ').trim();
                return (
                  <div key={key} className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
                    <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block truncate" title={formattedKey}>
                      {formattedKey}
                    </span>
                    <span className="font-mono font-bold text-[var(--text-primary)] text-xs block mt-0.5 truncate">
                      {typeof val === 'boolean' ? (val ? 'YES' : 'NO') : String(val)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Timestamp Footer */}
        <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)] font-mono pt-1">
          <span className="flex items-center gap-1">
            <Clock size={11} />
            Detected: {finding.formattedTimestamp}
          </span>
          <span>NeuroStackX v2.0 AI</span>
        </div>
      </GlassCardContent>
    </GlassCard>
  );
};
