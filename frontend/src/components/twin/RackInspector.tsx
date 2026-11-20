"use client";

import React from 'react';
import { RackInspectorProps } from './twin-types';
import { GlassCard, GlassCardHeader, GlassCardContent } from '../ui/glass-card';
import { StatusBadge } from '../ui/status-badge';
import { GlassButton } from '../ui/glass-button';
import { Database, X, Package, Layers, Focus, Calendar, AlertTriangle, Clock, ShieldAlert, BrainCircuit, Sparkles } from 'lucide-react';

export const RackInspector: React.FC<RackInspectorProps> = ({
  rack,
  aiFindings = [],
  decisions = [],
  onClose,
  onFocusRack,
  onSelectFinding,
  onSelectDecision,
  className = '',
}) => {
  const mapStatus = (statusStr?: string): "healthy" | "warning" | "critical" | "info" => {
    switch (statusStr?.toUpperCase()) {
      case 'HEALTHY':
        return 'healthy';
      case 'WARNING':
        return 'warning';
      case 'CRITICAL':
      case 'OVERLOADED':
        return 'critical';
      case 'LOW UTILIZATION':
      case 'LOW_UTILIZATION':
        return 'info';
      case 'UNKNOWN':
      case 'NO DATA':
        return 'warning';
      default:
        return 'healthy';
    }
  };

  if (!rack) {
    return (
      <GlassCard className={`flex flex-col justify-center items-center text-center p-8 h-full border-dashed ${className}`}>
        <div className="p-3.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-2xl border border-[var(--primary-purple)]/25 mb-3 shadow-2xs">
          <Layers className="w-6 h-6 animate-pulse" />
        </div>
        <h4 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          Spatial Rack Inspector
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-[240px] leading-relaxed">
          Hover over or click any 3D rack in the warehouse viewport to inspect physical capacity, utilization, and mapped batch stock.
        </p>
      </GlassCard>
    );
  }

  const utilPct = rack.utilization_percentage ?? (rack.capacity ? (rack.current_utilization / rack.capacity) * 100 : 0);
  const statusBadgeType = mapStatus(rack.status);
  const isNoData = rack.hasData === false || rack.status === 'UNKNOWN';
  const expiryRisks = (rack.expiry_risks || (rack as any).expiryRisks || []) as any[];

  return (
    <GlassCard className={`flex flex-col h-full overflow-hidden ${className}`}>
      {/* Header */}
      <GlassCardHeader className="flex flex-row items-center justify-between py-4 px-5 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-xl border border-[var(--primary-purple)]/25 shadow-2xs">
            <Database className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-black tracking-tight text-[var(--text-primary)] font-mono">
                RACK {rack.rack_code}
              </span>
              <StatusBadge 
                status={statusBadgeType} 
                label={isNoData ? 'NO DATA' : String(rack.status || 'Healthy')} 
              />
            </div>
            <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block mt-0.5">
              Zone: {rack.zone ? rack.zone.replace(/_/g, ' ') : 'General Storage'}
            </span>
          </div>
        </div>

        <button
          onClick={onClose}
          className="p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] rounded-lg transition-colors cursor-pointer"
          aria-label="Close inspector"
        >
          <X className="w-4 h-4" />
        </button>
      </GlassCardHeader>

      {/* Content */}
      <GlassCardContent className="p-5 flex-1 overflow-y-auto space-y-5">
        {isNoData && (
          <div className="p-3 bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] rounded-xl text-center space-y-1">
            <span className="font-bold text-[10px] uppercase tracking-wider text-[var(--state-warning)] flex items-center justify-center gap-1">
              <ShieldAlert className="w-3.5 h-3.5 text-[var(--state-warning)]" />
              Unsynchronized Physical Bay
            </span>
            <p className="text-[11px] text-[var(--text-secondary)] leading-snug">
              No active database record mapped to rack {rack.rack_code}. Physical location is currently unassigned.
            </p>
          </div>
        )}

        {/* Metric Cards Grid */}
        <div className="grid grid-cols-2 gap-2.5 font-mono text-xs">
          <div className="p-3 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)]">
            <span className="text-[9px] text-[var(--text-muted)] font-bold uppercase block tracking-wider mb-0.5">
              Used Capacity
            </span>
            <span className="text-base font-black text-[var(--text-primary)]">
              {rack.current_utilization} <span className="text-xs font-normal text-[var(--text-secondary)]">/ {rack.capacity}</span>
            </span>
          </div>

          <div className="p-3 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)]">
            <span className="text-[9px] text-[var(--text-muted)] font-bold uppercase block tracking-wider mb-0.5">
              Utilization
            </span>
            <span className={`text-base font-black ${
              rack.status === 'OVERLOADED' ? 'text-[var(--state-error)]' :
              rack.status === 'CRITICAL' ? 'text-[var(--state-error)]' :
              rack.status === 'WARNING' ? 'text-[var(--state-warning)]' :
              'text-[var(--primary-purple)]'
            }`}>
              {utilPct.toFixed(1)}%
            </span>
          </div>
        </div>

        {/* Utilization Bar */}
        <div className="space-y-1.5">
          <div className="flex justify-between text-[10px] font-bold uppercase text-[var(--text-secondary)]">
            <span>Storage Load</span>
            <span>{utilPct.toFixed(0)}% Allocated</span>
          </div>
          <div className="w-full bg-[var(--bg-surface-elevated)] h-2 rounded-full overflow-hidden border border-[var(--border-app)]">
            <div
              className={`h-full transition-all duration-500 ${
                rack.status === 'OVERLOADED' || rack.status === 'CRITICAL'
                  ? 'bg-rose-500'
                  : rack.status === 'WARNING'
                  ? 'bg-amber-400'
                  : 'bg-emerald-500'
              }`}
              style={{ width: `${Math.min(100, utilPct)}%` }}
            />
          </div>
        </div>

        {/* Active AI & Computer Vision Spatial Insights */}
        {(() => {
          const rackProductIds = new Set(rack.products?.map((p) => p.product_id || p.product?.id) || []);
          const matchingAIFindings = aiFindings.filter(
            (f) =>
              (f.rackCode && f.rackCode.toUpperCase() === rack.rack_code.toUpperCase()) ||
              (f.productId && rackProductIds.has(f.productId))
          );

          if (matchingAIFindings.length === 0) return null;

          return (
            <div className="p-3 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl space-y-2 shadow-2xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[var(--primary-purple)] text-[10px] font-bold uppercase tracking-wider">
                  <BrainCircuit className="w-3.5 h-3.5" />
                  <span>AI & CV Intelligence ({matchingAIFindings.length})</span>
                </div>
                <span className="text-[9px] font-mono text-[var(--primary-purple)] font-bold bg-[var(--bg-card)] px-1.5 py-0.5 rounded border border-[var(--primary-purple)]/25">
                  REAL MODELS
                </span>
              </div>

              <div className="space-y-1.5">
                {matchingAIFindings.map((finding) => (
                  <div
                    key={finding.id}
                    onClick={() => onSelectFinding && onSelectFinding(finding)}
                    className="p-2 bg-[var(--bg-card)] rounded-lg border border-[var(--border-app)] text-[11px] cursor-pointer hover:border-[var(--primary-purple)] transition-all shadow-2xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[var(--text-primary)] truncate max-w-[180px]">
                        {finding.title}
                      </span>
                      <span className={`text-[9px] font-bold uppercase px-1.5 py-0.2 rounded ${
                        finding.severity === 'CRITICAL' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]' :
                        finding.severity === 'WARNING' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border border-[var(--state-warning-border)]' :
                        finding.severity === 'HEALTHY' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)]' :
                        'bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)]'
                      }`}>
                        {finding.severity}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-[var(--text-secondary)] mt-1">
                      <span>{finding.source} • {finding.modelStatus}</span>
                      <span className="font-mono text-[var(--primary-purple)] font-semibold">{finding.confidencePercentage}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })()}

        {/* Active Executive Decisions Targeting This Rack */}
        {(() => {
          const rackProductIds = new Set(rack.products?.map((p) => p.product_id || p.product?.id) || []);
          const matchingDecisions = decisions.filter(
            (d) =>
              (d.rackCode && d.rackCode.toUpperCase() === rack.rack_code.toUpperCase()) ||
              (d.productId && rackProductIds.has(d.productId))
          );

          if (matchingDecisions.length === 0) return null;

          return (
            <div className="p-3 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl space-y-2 shadow-2xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[var(--primary-purple)] text-[10px] font-bold uppercase tracking-wider">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Executive Decisions ({matchingDecisions.length})</span>
                </div>
                <span className="text-[9px] font-mono text-[var(--primary-purple)] font-bold bg-[var(--bg-card)] px-1.5 py-0.5 rounded border border-[var(--primary-purple)]/25">
                  BRAIN CONSENSUS
                </span>
              </div>

              <div className="space-y-1.5">
                {matchingDecisions.map((decision) => (
                  <div
                    key={decision.id}
                    onClick={() => onSelectDecision && onSelectDecision(decision)}
                    className="p-2 bg-[var(--bg-card)] rounded-lg border border-[var(--border-app)] text-[11px] cursor-pointer hover:border-[var(--primary-purple)] transition-all shadow-2xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[var(--text-primary)] truncate max-w-[170px]">
                        {decision.finalDecision}
                      </span>
                      <span className={`text-[9px] font-bold uppercase px-1.5 py-0.2 rounded ${
                        decision.riskLevel === 'CRITICAL' || decision.riskLevel === 'HIGH' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]' :
                        decision.riskLevel === 'MEDIUM' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border border-[var(--state-warning-border)]' :
                        'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/25'
                      }`}>
                        {decision.riskLevel}
                      </span>
                    </div>
                    <p className="text-[10px] text-[var(--text-secondary)] line-clamp-1 mt-0.5">
                      {decision.decisionReason}
                    </p>
                    <div className="flex items-center justify-between text-[10px] text-[var(--text-muted)] mt-1">
                      <span>{decision.autonomyState?.replace(/_/g, ' ') || 'PROPOSED'}</span>
                      <span className="font-mono text-[var(--primary-purple)] font-semibold">{decision.confidencePercentage || `${Math.round(decision.confidenceScore * 100)}%`}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })()}

        {/* Impending Expiry Risks Alert */}
        {expiryRisks.length > 0 && (
          <div className="p-3 bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] rounded-xl space-y-1.5 shadow-2xs">
            <div className="flex items-center gap-1.5 text-[var(--state-warning)] text-[10px] font-bold uppercase tracking-wider">
              <AlertTriangle className="w-3.5 h-3.5" />
              <span>Impending Expiry Risk ({expiryRisks.length})</span>
            </div>
            {expiryRisks.map((risk, idx) => (
              <div key={idx} className="flex justify-between items-center text-[10px] text-[var(--text-primary)] font-mono">
                <span>{risk.product_name || risk.productName} ({risk.batch_number || risk.batchNumber})</span>
                <span className="font-bold text-[var(--state-error)]">{risk.days_remaining || risk.daysRemaining} days left</span>
              </div>
            ))}
          </div>
        )}

        {/* Stored Products Section */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-wider flex items-center gap-1.5">
              <Package className="w-3.5 h-3.5 text-[var(--primary-purple)]" />
              Stored Physical Inventory
            </span>
            <span className="text-[10px] font-mono font-bold text-[var(--text-muted)]">
              {rack.products?.length || 0} SKUs
            </span>
          </div>

          {!rack.products || rack.products.length === 0 ? (
            <div className="p-4 rounded-xl border border-dashed border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-center text-xs text-[var(--text-muted)] italic">
              {rack.current_utilization === 0 
                ? "0 units stored • Physical rack is currently empty."
                : "No active products mapped to this rack."}
            </div>
          ) : (
            <div className="space-y-2 max-h-[220px] overflow-y-auto pr-1">
              {rack.products.map((item) => {
                const prodName = item.product?.name || (item as any).productName || `Product #${item.product_id || (item as any).productId}`;
                const prodSku = item.product?.sku || (item as any).sku || 'N/A';
                const batchNumber = item.batch?.batch_number || (item.batch as any)?.batchNumber;
                const expiryDate = item.batch?.expiry_date || (item.batch as any)?.expiryDate;

                return (
                  <div
                    key={item.id}
                    className="p-3 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] shadow-2xs space-y-1.5"
                  >
                    <div className="flex justify-between items-start gap-2">
                      <span className="font-semibold text-xs text-[var(--text-primary)] leading-tight">
                        {prodName}
                      </span>
                      <span className="shrink-0 text-[10px] font-mono font-bold bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] px-2 py-0.5 rounded-md border border-[var(--primary-purple)]/25">
                        Qty: {item.quantity}
                      </span>
                    </div>

                    <div className="flex justify-between items-center text-[10px] text-[var(--text-secondary)]">
                      <span className="font-mono">SKU: {prodSku}</span>
                      {batchNumber ? (
                        <span className="font-mono text-[var(--text-secondary)] flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-[var(--text-muted)]" />
                          Batch {batchNumber}
                        </span>
                      ) : (
                        <span className="text-[10px] text-[var(--text-muted)] italic">No batch data available</span>
                      )}
                    </div>

                    {expiryDate && (
                      <div className="flex items-center gap-1 text-[10px] text-[var(--state-warning)] font-mono mt-0.5">
                        <Clock className="w-3 h-3" />
                        <span>Expires: {new Date(expiryDate).toLocaleDateString()}</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="pt-2 border-t border-[var(--border-subtle)] flex items-center gap-2">
          {onFocusRack && (
            <GlassButton
              variant="outline"
              size="sm"
              icon={<Focus className="w-3.5 h-3.5 text-[var(--primary-purple)]" />}
              onClick={() => onFocusRack(rack.rack_code)}
              className="flex-1 text-xs"
            >
              Focus 3D View
            </GlassButton>
          )}
          <GlassButton
            variant="secondary"
            size="sm"
            onClick={onClose}
            className="text-xs"
          >
            Deselect
          </GlassButton>
        </div>
      </GlassCardContent>
    </GlassCard>
  );
};
