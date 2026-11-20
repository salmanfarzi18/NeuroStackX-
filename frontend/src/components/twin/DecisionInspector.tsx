"use client";

import React, { useState } from 'react';
import { DecisionTwinState } from './decision-twin-adapter';
import { GlassCard, GlassCardHeader, GlassCardContent } from '../ui/glass-card';
import { StatusBadge } from '../ui/status-badge';
import { GlassButton } from '../ui/glass-button';
import {
  Sparkles,
  X,
  Focus,
  ShieldCheck,
  AlertTriangle,
  Layers,
  CheckCircle2,
  XCircle,
  Brain,
  GitMerge,
  Building,
  Check,
} from 'lucide-react';
import { api } from '@/lib/api';

export interface DecisionInspectorProps {
  decision: DecisionTwinState | null;
  onClose: () => void;
  onFocusDecision?: (decisionId: string) => void;
  onFocusRack?: (rackCode: string) => void;
  onDecisionUpdated?: (updatedDecision: any) => void;
  className?: string;
}

export const DecisionInspector: React.FC<DecisionInspectorProps> = ({
  decision,
  onClose,
  onFocusDecision,
  onFocusRack,
  onDecisionUpdated,
  className = '',
}) => {
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [actionFeedback, setActionFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  if (!decision) {
    return (
      <GlassCard className={`flex flex-col justify-center items-center text-center p-8 h-full border-dashed ${className}`}>
        <div className="p-3.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-2xl border border-[var(--primary-purple)]/25 mb-3 shadow-2xs">
          <Sparkles className="w-6 h-6 animate-pulse" />
        </div>
        <h4 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-1">
          Executive Decision Inspector
        </h4>
        <p className="text-xs text-[var(--text-secondary)] max-w-[240px] leading-relaxed">
          Click any 3D Decision diamond or select a decision from the Executive Intelligence Ledger to inspect real multi-agent consensus, explainable rationale, and autonomy governance.
        </p>
      </GlassCard>
    );
  }

  const handleApprove = async () => {
    setActionLoading('approve');
    setActionFeedback(null);
    try {
      const res = await api.agents.executive.approve(decision.numericId);
      setActionFeedback({ type: 'success', message: 'Decision approved and queued for execution' });
      if (onDecisionUpdated) {
        onDecisionUpdated(res);
      }
    } catch (err: any) {
      setActionFeedback({ type: 'error', message: err?.message || 'Failed to approve decision' });
    } finally {
      setActionLoading(null);
    }
  };

  const handleReject = async () => {
    setActionLoading('reject');
    setActionFeedback(null);
    try {
      const res = await api.agents.executive.reject(decision.numericId);
      setActionFeedback({ type: 'success', message: 'Decision rejected and archived' });
      if (onDecisionUpdated) {
        onDecisionUpdated(res);
      }
    } catch (err: any) {
      setActionFeedback({ type: 'error', message: err?.message || 'Failed to reject decision' });
    } finally {
      setActionLoading(null);
    }
  };

  const riskStatus: "critical" | "warning" | "healthy" | "info" =
    decision.riskLevel === 'CRITICAL' || decision.riskLevel === 'HIGH' ? 'critical' :
    decision.riskLevel === 'MEDIUM' ? 'warning' : 'healthy';

  const autonomyStatus: "healthy" | "warning" | "critical" | "info" =
    decision.autonomyState === 'AUTO_APPROVED' ? 'healthy' :
    decision.autonomyState === 'PENDING_APPROVAL' ? 'warning' :
    decision.autonomyState === 'REQUIRES_REVIEW' ? 'warning' : 'critical';

  const isApproved = decision.status.toUpperCase() === 'APPROVED' || decision.status.toUpperCase() === 'EXECUTED' || decision.status.toUpperCase() === 'COMPLETED';
  const isPending = decision.status.toUpperCase() === 'PENDING';
  const isRejected = decision.status.toUpperCase() === 'REJECTED';

  const executionStatus: "healthy" | "warning" | "critical" | "info" =
    isApproved ? 'healthy' : isPending ? 'warning' : isRejected ? 'critical' : 'info';

  const agentFindings = decision.agentFindings || [];
  const conflicts = decision.conflicts || [];
  const hasConflicts = decision.hasConflicts || conflicts.length > 0;

  return (
    <GlassCard className={`flex flex-col h-full overflow-hidden ${className}`}>
      {/* Inspector Header */}
      <GlassCardHeader className="py-3 px-4 border-b border-[var(--border-subtle)] flex flex-row items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="p-1.5 rounded-lg bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/25 shrink-0">
            <Sparkles size={16} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-black text-[var(--text-primary)] truncate block">
                {decision.finalDecision}
              </span>
            </div>
            <span className="text-[10px] text-[var(--text-muted)] font-mono block">
              DECISION #{decision.numericId} • Type: {decision.decisionType}
            </span>
          </div>
        </div>

        <button
          onClick={onClose}
          className="text-[var(--text-muted)] hover:text-[var(--text-primary)] p-1 rounded-lg hover:bg-[var(--bg-hover)] transition-colors cursor-pointer"
          title="Close Inspector"
          aria-label="Close Decision Inspector"
        >
          <X size={15} />
        </button>
      </GlassCardHeader>

      {/* Main Inspector Scrollable Body */}
      <GlassCardContent className="p-4 space-y-4 overflow-y-auto flex-1 text-xs">
        {/* Status Feedback Banner */}
        {actionFeedback && (
          <div
            className={`p-2.5 rounded-xl border text-[11px] font-medium flex items-center justify-between gap-2 ${
              actionFeedback.type === 'success'
                ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]'
                : 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]'
            }`}
          >
            <div className="flex items-center gap-1.5">
              {actionFeedback.type === 'success' ? <Check size={14} /> : <AlertTriangle size={14} />}
              <span>{actionFeedback.message}</span>
            </div>
            <button
              onClick={() => setActionFeedback(null)}
              className="text-[var(--text-muted)] hover:text-[var(--text-primary)] p-0.5 cursor-pointer"
            >
              <X size={12} />
            </button>
          </div>
        )}

        {/* Status & Autonomy Policy Bar */}
        <div className="flex items-center justify-between gap-2 flex-wrap bg-[var(--bg-surface-elevated)] p-2.5 rounded-xl border border-[var(--border-app)]">
          <div className="flex items-center gap-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">Risk:</span>
            <StatusBadge status={riskStatus} label={decision.riskLevel} />
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">Policy:</span>
            <StatusBadge status={autonomyStatus} label={decision.autonomyState.replace(/_/g, ' ')} />
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">State:</span>
            <StatusBadge status={executionStatus} label={decision.status} />
          </div>
        </div>

        {/* Explainable Reasoning & Executive Synthesis */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
            <Brain size={12} className="text-[var(--primary-purple)]" />
            Explainable Decision Synthesis
          </span>
          <p className="text-[var(--text-primary)] leading-relaxed font-semibold">
            {decision.finalDecision}
          </p>
          {decision.decisionReason && (
            <p className="text-[var(--text-secondary)] leading-relaxed text-[11px] bg-[var(--bg-card)] p-2.5 rounded-lg border border-[var(--border-subtle)]">
              {decision.decisionReason}
            </p>
          )}
        </div>

        {/* Spatial Target Card */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <Building size={12} className="text-[var(--primary-purple)]" />
              Spatial Target & Product
            </span>
            {decision.isSpatial && (
              <span className="text-[10px] font-mono text-[var(--state-success)] font-bold flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--state-success)]" />
                3D SPATIAL MAPPED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Target Rack</span>
              <span className="font-mono font-black text-[var(--text-primary)] text-sm block mt-0.5">
                {decision.rackCode ? `Rack ${decision.rackCode}` : 'All Racks / Zone'}
              </span>
            </div>
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Target Zone</span>
              <span className="font-semibold text-[var(--text-secondary)] block mt-0.5 truncate">
                {decision.zoneName || 'General Storage'}
              </span>
            </div>
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">SKU / Product</span>
              <span className="font-mono font-semibold text-[var(--text-primary)] block mt-0.5 truncate" title={decision.productName || decision.sku}>
                {decision.productName || decision.sku}
              </span>
            </div>
            <div className="bg-[var(--bg-card)] p-2 rounded-lg border border-[var(--border-subtle)]">
              <span className="text-[9px] text-[var(--text-muted)] uppercase font-bold block">Confidence Score</span>
              <span className="font-mono font-black text-[var(--primary-purple)] text-sm block mt-0.5">
                {decision.confidencePercentage || `${Math.round(decision.confidenceScore * 100)}%`}
              </span>
            </div>
          </div>

          {/* Spatial Focus Action Button */}
          <div className="flex gap-2 pt-1">
            {decision.isSpatial && (
              <GlassButton
                size="sm"
                variant="outline"
                className="w-full text-xs font-semibold flex items-center justify-center gap-1.5"
                onClick={() => {
                  if (onFocusDecision) {
                    onFocusDecision(decision.id);
                  }
                  if (onFocusRack && decision.rackCode) {
                    onFocusRack(decision.rackCode);
                  }
                }}
              >
                <Focus size={13} className="text-[var(--primary-purple)]" />
                <span>Focus Diamond in 3D</span>
              </GlassButton>
            )}
            {decision.rackCode && (
              <GlassButton
                size="sm"
                variant="outline"
                className="w-full text-xs font-semibold flex items-center justify-center gap-1.5"
                onClick={() => {
                  if (onFocusRack && decision.rackCode) {
                    onFocusRack(decision.rackCode);
                  }
                }}
              >
                <Layers size={13} className="text-[var(--text-secondary)]" />
                <span>Inspect Rack {decision.rackCode}</span>
              </GlassButton>
            )}
          </div>
        </div>

        {/* Multi-Agent Findings Grid */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <Layers size={12} className="text-[var(--primary-purple)]" />
              Contributing Multi-Agent Consensus ({agentFindings.length})
            </span>
          </div>

          {agentFindings.length === 0 ? (
            <p className="text-[11px] text-[var(--text-muted)] italic">No individual sub-agent findings recorded.</p>
          ) : (
            <div className="space-y-1.5">
              {agentFindings.map((findingItem, idx) => {
                const formattedAgentName = findingItem.agentName.replace(/_/g, ' ').toUpperCase();
                const confidence = findingItem.confidence !== undefined ? `${Math.round(findingItem.confidence * 100)}%` : null;

                return (
                  <div key={idx} className="p-2.5 bg-[var(--bg-card)] rounded-lg border border-[var(--border-subtle)] flex flex-col gap-1">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[10px] font-bold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-1.5 py-0.5 rounded">
                        {formattedAgentName}
                      </span>
                      {confidence && (
                        <span className="text-[9px] font-mono font-semibold text-[var(--text-secondary)]">
                          Conf: {confidence}
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] text-[var(--text-primary)] leading-snug font-medium">
                      {findingItem.decision || findingItem.recommendedAction || findingItem.reason}
                    </p>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Conflict Resolution Engine Rationale */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
              <GitMerge size={12} className="text-[var(--primary-purple)]" />
              Conflict Engine & Resolution Policy
            </span>
            <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${hasConflicts ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]' : 'bg-[var(--state-success-bg)] text-[var(--state-success)]'}`}>
              {hasConflicts ? `${conflicts.length} CONFLICTS RESOLVED` : 'CONSENSUS ALIGNED'}
            </span>
          </div>

          {hasConflicts ? (
            <div className="space-y-1.5">
              {conflicts.map((conflict, idx) => (
                <div key={idx} className="p-2 bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] rounded-lg text-[11px]">
                  <span className="font-bold text-[var(--state-warning)] block mb-0.5">
                    {conflict.conflictType} ({conflict.agentsInvolved})
                  </span>
                  <p className="text-[var(--text-primary)] leading-snug">
                    {conflict.resolution || conflict.conflictDescription}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
              No conflicting objectives were detected among the specialized agents. The executive brain verified alignment across demand forecasting, stock thresholds, and inventory cost constraints.
            </p>
          )}
        </div>

        {/* Governance Approval & Rejection Actions */}
        <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] shadow-2xs space-y-2">
          <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider flex items-center gap-1">
            <ShieldCheck size={12} className="text-[var(--primary-purple)]" />
            Autonomy Governance Actions
          </span>

          {isPending ? (
            <div className="space-y-2 pt-1">
              <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">
                This decision requires operator review under the Risk-Based Autonomy Policy ({decision.riskLevel} Risk).
              </p>
              <div className="flex items-center gap-2">
                <GlassButton
                  size="sm"
                  variant="primary"
                  className="flex-1 text-xs font-semibold bg-[var(--btn-success)] hover:opacity-90 text-white flex items-center justify-center gap-1.5 shadow-xs"
                  onClick={handleApprove}
                  disabled={actionLoading !== null}
                >
                  <CheckCircle2 size={13} />
                  <span>{actionLoading === 'approve' ? 'Approving...' : 'Approve Decision'}</span>
                </GlassButton>
                <GlassButton
                  size="sm"
                  variant="danger"
                  className="flex-1 text-xs font-semibold flex items-center justify-center gap-1.5"
                  onClick={handleReject}
                  disabled={actionLoading !== null}
                >
                  <XCircle size={13} />
                  <span>{actionLoading === 'reject' ? 'Rejecting...' : 'Reject Decision'}</span>
                </GlassButton>
              </div>
            </div>
          ) : (
            <div className="p-2.5 bg-[var(--bg-card)] rounded-lg border border-[var(--border-subtle)] flex items-center justify-between text-[11px]">
              <span className="text-[var(--text-secondary)] font-medium">
                Current Lifecycle State:
              </span>
              <span className="font-bold text-[var(--text-primary)] font-mono">
                {decision.status}
              </span>
            </div>
          )}
        </div>
      </GlassCardContent>
    </GlassCard>
  );
};
