'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { 
  Lightbulb, 
  Shield,
  AlertTriangle,
  DollarSign,
  Scale,
  TrendingUp,
  Zap,
  RefreshCw,
  Filter,
  Loader2,
  Bot,
  CheckCircle,
  XCircle
} from 'lucide-react';

const AGENT_META: Record<string, { label: string; icon: any; color: string }> = {
  demand_agent:      { label: 'Demand',     icon: TrendingUp,    color: 'text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25' },
  inventory_agent:   { label: 'Inventory',  icon: Shield,        color: 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]' },
  cost_agent:        { label: 'Cost',       icon: DollarSign,    color: 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]' },
  risk_agent:        { label: 'Risk',       icon: AlertTriangle, color: 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]' },
  slow_moving_agent: { label: 'Slow Moving',icon: Scale,         color: 'text-[var(--state-info)] bg-[var(--state-info-bg)] border-[var(--state-info-border)]' },
};

export default function RecommendationsPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager'].includes(user.role);
  const { success, error: toastError } = useToast();

  const [recs, setRecs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);
  const [actioningId, setActioningId] = useState<number | null>(null);

  const [activeAgent, setActiveAgent] = useState<string>('all');
  const [activePriority, setActivePriority] = useState<string>('all');
  const [activeStatus, setActiveStatus] = useState<string>('all');

  const fetchRecs = useCallback(async () => {
    try {
      setLoading(true);
      const [oldRecs, newRecs] = await Promise.allSettled([
        api.ai.getRecommendations(),
        api.agents.getAllRecommendations(),
      ]);

      const combined: any[] = [];
      const seenIds = new Set<number>();

      if (newRecs.status === 'fulfilled' && Array.isArray(newRecs.value)) {
        for (const r of newRecs.value) {
          combined.push(r);
          seenIds.add(r.id);
        }
      }
      if (oldRecs.status === 'fulfilled' && Array.isArray(oldRecs.value)) {
        for (const r of oldRecs.value) {
          if (!seenIds.has(r.id)) combined.push(r);
        }
      }

      const priorityOrder: Record<string, number> = { Critical: 0, High: 1, Medium: 2, Low: 3 };
      combined.sort((a, b) => {
        const pa = priorityOrder[a.priority] ?? (a.impact_score >= 0.8 ? 0 : a.impact_score >= 0.5 ? 1 : 2);
        const pb = priorityOrder[b.priority] ?? (b.impact_score >= 0.8 ? 0 : b.impact_score >= 0.5 ? 1 : 2);
        return pa - pb;
      });

      setRecs(combined);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchRecs(); }, [fetchRecs]);

  const handleRunAll = async () => {
    setIsRunning(true);
    try {
      await api.agents.runAll();
      success('AI agents executed! Recommendations updated.');
      await fetchRecs();
    } catch (e: any) {
      toastError(e.message || 'Failed to run agents');
    }
    setIsRunning(false);
  };

  const handleRecAction = async (id: number, status: 'approved' | 'dismissed') => {
    if (!isWritable) {
      toastError('Only admins and managers can approve or dismiss recommendations.');
      return;
    }
    setActioningId(id);
    try {
      try {
        await api.agents.updateRecommendationStatus(id, status);
      } catch {
        await api.ai.updateRecommendation(id, status);
      }
      success(`Recommendation ${status}.`);
      fetchRecs();
    } catch (e: any) {
      toastError(e.message || 'Operation failed');
    } finally {
      setActioningId(null);
    }
  };

  const getEffectivePriority = (rec: any): string => {
    if (rec.priority) return rec.priority;
    if (rec.impact_score >= 0.8) return 'High';
    if (rec.impact_score >= 0.5) return 'Medium';
    return 'Low';
  };

  const criticalCount  = recs.filter(r => getEffectivePriority(r) === 'Critical').length;
  const highCount      = recs.filter(r => getEffectivePriority(r) === 'High').length;
  const medCount       = recs.filter(r => getEffectivePriority(r) === 'Medium').length;
  const pendingCount   = recs.filter(r => r.action_status === 'pending').length;
  const approvedCount  = recs.filter(r => r.action_status === 'approved').length;

  const agentCounts = Object.keys(AGENT_META).reduce<Record<string, number>>((acc, k) => {
    acc[k] = recs.filter(r => r.agent_id === k).length;
    return acc;
  }, {});

  const filteredRecs = recs.filter(r => {
    if (activeAgent !== 'all' && r.agent_id !== activeAgent) return false;
    if (activePriority !== 'all' && getEffectivePriority(r) !== activePriority) return false;
    if (activeStatus !== 'all' && r.action_status !== activeStatus) return false;
    return true;
  });

  const priorityConfig = (p: string) => {
    switch (p) {
      case 'Critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      case 'High':     return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
      case 'Medium':   return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]';
      default:         return 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]';
    }
  };

  const statusConfig = (s: string) => {
    switch (s) {
      case 'approved':  return 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]';
      case 'dismissed': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      default:          return 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]';
    }
  };

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Lightbulb size={18} />
            </div>
            <span>Unified AI Recommendations Feed</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Consolidated recommendations from all 5 AI agents — Demand, Inventory, Cost, Risk, and Slow Moving.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={fetchRecs}
            className="px-3.5 py-2 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)] rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw size={13} /> Refresh
          </button>
          <button
            onClick={handleRunAll}
            disabled={isRunning}
            className="px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold transition-all shadow-sm flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
          >
            {isRunning ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}
            {isRunning ? 'Running Agents...' : 'Run All Agents'}
          </button>
        </div>
      </div>

      {/* STATS ROW */}
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4">
        {[
          { label: 'Critical', value: criticalCount, color: 'text-[var(--state-error)]', borderColor: 'border-[var(--state-error-border)]' },
          { label: 'High Priority', value: highCount, color: 'text-[var(--state-warning)]', borderColor: 'border-[var(--state-warning-border)]' },
          { label: 'Medium Priority', value: medCount, color: 'text-[var(--state-info)]', borderColor: 'border-[var(--state-info-border)]' },
          { label: 'Pending Action', value: pendingCount, color: 'text-[var(--primary-purple)]', borderColor: 'border-[var(--primary-purple)]/30' },
          { label: 'Approved', value: approvedCount, color: 'text-[var(--state-success)]', borderColor: 'border-[var(--state-success-border)]' },
        ].map(stat => (
          <div key={stat.label} className={`glass-card p-4 border ${stat.borderColor}`}>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">{stat.label}</span>
            <h4 className={`text-2xl font-black mt-1 font-mono ${stat.color}`}>{stat.value}</h4>
          </div>
        ))}
      </div>

      {/* AGENT FILTER PILLS */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => setActiveAgent('all')}
          className={`px-3.5 py-1.5 text-[11px] font-bold rounded-full border transition-all cursor-pointer flex items-center gap-1.5 ${
            activeAgent === 'all' ? 'bg-[var(--btn-primary)] text-white border-[var(--btn-primary)]' : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
          }`}
        >
          <Bot size={12} />All Agents ({recs.length})
        </button>
        {Object.entries(AGENT_META).map(([key, meta]) => {
          const Icon = meta.icon;
          const count = agentCounts[key] || 0;
          return (
            <button
              key={key}
              onClick={() => setActiveAgent(key)}
              className={`px-3.5 py-1.5 text-[11px] font-bold rounded-full border transition-all cursor-pointer flex items-center gap-1.5 ${
                activeAgent === key ? meta.color : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
              }`}
            >
              <Icon size={12} />{meta.label} ({count})
            </button>
          );
        })}
      </div>

      {/* FILTER BAR */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--text-secondary)]">
          <Filter size={12} /> Filters:
        </div>
        <div className="flex bg-[var(--bg-surface-elevated)] p-1 rounded-xl border border-[var(--border-app)] flex-wrap">
          {['all', 'Critical', 'High', 'Medium', 'Low'].map(p => (
            <button
              key={p}
              onClick={() => setActivePriority(p)}
              className={`px-3 py-1 text-[10px] font-bold rounded-lg cursor-pointer transition-all ${
                activePriority === p ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] shadow-2xs border border-[var(--border-app)]' : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              {p === 'all' ? 'All Priorities' : p}
            </button>
          ))}
        </div>
        <div className="flex bg-[var(--bg-surface-elevated)] p-1 rounded-xl border border-[var(--border-app)] flex-wrap">
          {['all', 'pending', 'approved', 'dismissed'].map(s => (
            <button
              key={s}
              onClick={() => setActiveStatus(s)}
              className={`px-3 py-1 text-[10px] font-bold rounded-lg cursor-pointer transition-all ${
                activeStatus === s ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] shadow-2xs border border-[var(--border-app)]' : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              {s === 'all' ? 'All Statuses' : s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
        <span className="text-[11px] font-medium text-[var(--text-muted)] ml-auto">{filteredRecs.length} of {recs.length} recommendations</span>
      </div>

      {/* RECOMMENDATIONS LIST */}
      <div className="glass-card p-6">
        {loading ? (
          <div className="flex h-40 items-center justify-center gap-3">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
            <span className="text-xs text-[var(--text-secondary)]">Loading recommendations...</span>
          </div>
        ) : filteredRecs.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3">
            <Zap size={32} className="text-[var(--text-muted)]" />
            <p className="text-sm font-semibold text-[var(--text-secondary)]">No recommendations found.</p>
            <p className="text-xs text-[var(--text-muted)]">Click &ldquo;Run All Agents&rdquo; to generate AI-powered recommendations.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredRecs.map((rec) => {
              const priority = getEffectivePriority(rec);
              const agentMeta = AGENT_META[rec.agent_id] || { label: rec.agent_id, icon: Bot, color: 'text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)] border-[var(--border-app)]' };
              const AgentIcon = agentMeta.icon;
              return (
                <div
                  key={rec.id}
                  className={`bg-[var(--bg-surface-elevated)] p-5 rounded-xl border transition-all ${
                    priority === 'Critical' ? 'border-[var(--state-error-border)]' : 'border-[var(--border-app)]'
                  }`}
                >
                  <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                    <div className="space-y-2.5 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full border flex items-center gap-1 ${agentMeta.color}`}>
                          <AgentIcon size={10} />
                          {agentMeta.label} Agent
                        </span>
                        <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full border ${priorityConfig(priority)}`}>
                          {priority}
                        </span>
                        {rec.type && (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full border bg-[var(--bg-card)] border-[var(--border-app)] text-[var(--text-secondary)] uppercase">
                            {rec.type.replace(/_/g, ' ')}
                          </span>
                        )}
                        <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full border ${statusConfig(rec.action_status)}`}>
                          {rec.action_status}
                        </span>
                        {rec.product_name && (
                          <span className="text-[10px] px-2.5 py-0.5 rounded-full border bg-[var(--bg-card)] border-[var(--border-app)] text-[var(--text-primary)] font-medium">
                            📦 {rec.product_name}
                          </span>
                        )}
                      </div>

                      <h4 className="text-sm font-bold text-[var(--text-primary)] leading-snug">{rec.title}</h4>
                      <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{rec.description}</p>
                      
                      <div className="flex flex-wrap gap-4 pt-1 text-[11px] text-[var(--text-muted)]">
                        <span>
                          Impact: <span className="text-[var(--state-success)] font-bold">{((rec.impact_score || 0) * 100).toFixed(0)}%</span>
                        </span>
                        {rec.confidence_score && (
                          <span>
                            Confidence: <span className="text-[var(--primary-purple)] font-bold">{(rec.confidence_score * 100).toFixed(0)}%</span>
                          </span>
                        )}
                        {rec.created_at && (
                          <span>
                            Generated: <span className="text-[var(--text-secondary)]">{new Date(rec.created_at).toLocaleString()}</span>
                          </span>
                        )}
                      </div>
                    </div>

                    {rec.action_status === 'pending' && isWritable && (
                      <div className="flex gap-2 shrink-0 md:self-start mt-1">
                        <button
                          onClick={() => handleRecAction(rec.id, 'dismissed')}
                          disabled={actioningId === rec.id}
                          className="p-2.5 text-[var(--text-secondary)] hover:text-[var(--state-error)] hover:bg-[var(--state-error-bg)] rounded-xl border border-[var(--border-app)] transition-all cursor-pointer disabled:opacity-30"
                          title="Dismiss"
                          aria-label="Dismiss Recommendation"
                        >
                          {actioningId === rec.id ? <Loader2 size={14} className="animate-spin" /> : <XCircle size={14} />}
                        </button>
                        <button
                          onClick={() => handleRecAction(rec.id, 'approved')}
                          disabled={actioningId === rec.id}
                          className="px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-1.5 cursor-pointer transition-all shadow-sm disabled:opacity-30"
                        >
                          <CheckCircle size={14} />
                          <span>Approve</span>
                        </button>
                      </div>
                    )}
                    {rec.action_status !== 'pending' && (
                      <div className="shrink-0">
                        {rec.action_status === 'approved' ? (
                          <CheckCircle size={18} className="text-[var(--state-success)] mt-1" />
                        ) : (
                          <XCircle size={18} className="text-[var(--state-error)] mt-1" />
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
