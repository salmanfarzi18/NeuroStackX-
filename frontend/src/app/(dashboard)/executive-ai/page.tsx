'use client';

import { useState, useEffect } from 'react';
import { api } from '@/lib/api';
import { 
  CheckCircle, ShieldAlert, Zap,
  Clock, Activity, BookOpen, BrainCircuit, Play
} from 'lucide-react';

export default function ExecutiveDecisionCenter() {
  const [decisions, setDecisions] = useState<any[]>([]);
  const [conflicts, setConflicts] = useState<any[]>([]);
  const [knowledgeBase, setKnowledgeBase] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const decs = await api.agents.executive.decisions();
      const confs = await api.agents.executive.conflicts();
      const kb = await api.agents.executive.knowledgeBase();
      setDecisions(decs);
      setConflicts(confs);
      setKnowledgeBase(kb);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  const runExecutiveAgent = async () => {
    setRunning(true);
    try {
      await api.agents.runAll();
      await fetchData();
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setRunning(false);
    }
  };

  const getPriorityColor = (p: string) => {
    switch(p) {
      case 'Critical': return 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]';
      case 'High': return 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]';
      case 'Medium': return 'text-[var(--state-info)] bg-[var(--state-info-bg)] border-[var(--state-info-border)]';
      default: return 'text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)] border-[var(--border-app)]';
    }
  };

  if (loading && !running && decisions.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
      </div>
    );
  }

  const avgConfidence = decisions.length > 0 
    ? (decisions.reduce((acc, d) => acc + d.confidence_score, 0) / decisions.length) * 100 
    : 0;

  const avgScore = decisions.length > 0
    ? decisions.reduce((acc, d) => acc + d.executive_score, 0) / decisions.length
    : 0;

  const avgSuccess = knowledgeBase.length > 0
    ? knowledgeBase.reduce((acc, k) => acc + k.success_score, 0) / knowledgeBase.length
    : 0;

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <BrainCircuit size={18} />
            </div>
            <span>Executive Decision Center</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Central intelligence hub. Resolves conflicts, priorities, and generates final business decisions.
          </p>
        </div>
        <button
          onClick={runExecutiveAgent}
          disabled={running}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm transition-all ${
            running ? 'bg-[var(--btn-primary)]/60 text-white cursor-wait' : 'bg-[var(--btn-primary)] hover:opacity-90 text-white'
          }`}
        >
          {running ? <Activity size={16} className="animate-spin" /> : <Play size={16} />}
          <span>{running ? 'Running Agents...' : 'Generate New Decisions'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 rounded-xl">
              <BrainCircuit size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Total Decisions</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{decisions.length}</div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] rounded-xl">
              <CheckCircle size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Avg Confidence</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{avgConfidence.toFixed(1)}%</div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)] rounded-xl">
              <Activity size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Avg Executive Score</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{avgScore.toFixed(1)} / 100</div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 rounded-xl">
              <BookOpen size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Decision Effectiveness</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{avgSuccess.toFixed(1)}%</div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card overflow-hidden">
          <div className="px-6 py-4 border-b border-[var(--border-subtle)] flex justify-between items-center">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
              <ShieldAlert size={16} className="text-[var(--state-error)]" />
              <span>Conflict Resolution History</span>
            </h3>
            <span className="text-[11px] font-bold bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] px-2.5 py-0.5 rounded-full">
              {conflicts.length} Resolved
            </span>
          </div>
          <div className="p-6">
            {conflicts.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] text-center py-6">No conflicts detected recently.</p>
            ) : (
              <div className="space-y-4">
                {conflicts.map(c => (
                  <div key={c.id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                    <div className="flex justify-between mb-2">
                      <span className="text-xs font-bold text-[var(--state-error)]">{c.conflict_type}</span>
                      <span className="text-[11px] text-[var(--text-muted)] font-mono">{new Date(c.created_at).toLocaleTimeString()}</span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] mb-2.5">{c.conflict_description}</p>
                    <div className="text-xs text-[var(--state-success)] font-medium border-t border-[var(--border-subtle)] pt-2 flex items-start gap-2">
                      <Zap size={14} className="mt-0.5 shrink-0" />
                      <span>{c.resolution}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="glass-card overflow-hidden">
          <div className="px-6 py-4 border-b border-[var(--border-subtle)] flex justify-between items-center">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
              <BookOpen size={16} className="text-[var(--primary-purple)]" />
              <span>Executive Knowledge Base</span>
            </h3>
            <span className="text-[11px] font-bold bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/25 px-2.5 py-0.5 rounded-full">
              {knowledgeBase.length} Entries
            </span>
          </div>
          <div className="p-6">
            {knowledgeBase.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] text-center py-6">No historical data available.</p>
            ) : (
              <div className="space-y-4">
                {knowledgeBase.map(kb => (
                  <div key={kb.id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex items-center justify-between gap-4">
                    <div>
                      <div className="text-xs font-bold text-[var(--text-primary)] mb-1">Decision ID: #{kb.decision_id}</div>
                      <div className="text-xs text-[var(--text-secondary)]">{kb.business_impact}</div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className={`text-xs font-bold ${kb.success_score > 80 ? 'text-[var(--state-success)]' : 'text-[var(--state-warning)]'}`}>
                        {kb.outcome}
                      </div>
                      <div className="text-[11px] font-mono text-[var(--text-muted)]">Score: {kb.success_score.toFixed(1)}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="px-6 py-4 border-b border-[var(--border-subtle)]">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
            <Clock size={16} className="text-[var(--primary-purple)]" />
            <span>Decision Timeline</span>
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead className="bg-[var(--bg-table-header)] text-[var(--text-secondary)] font-bold uppercase tracking-wider border-b border-[var(--border-app)]">
              <tr>
                <th className="px-6 py-3.5">Product ID</th>
                <th className="px-6 py-3.5">Final Decision</th>
                <th className="px-6 py-3.5">Executive Score</th>
                <th className="px-6 py-3.5">Risk Level</th>
                <th className="px-6 py-3.5">Priority</th>
                <th className="px-6 py-3.5">Autonomy Status</th>
                <th className="px-6 py-3.5">Reasoning</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
              {decisions.map((d) => (
                <tr key={d.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                  <td className="px-6 py-4 font-mono text-[var(--text-secondary)]">#{d.product_id}</td>
                  <td className="px-6 py-4">
                    <span className="font-semibold text-[var(--text-primary)]">{d.final_decision}</span>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <div className="w-full bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-full h-2 max-w-[64px]">
                        <div className="bg-[var(--primary-purple)] h-full rounded-full" style={{ width: `${d.executive_score}%` }}></div>
                      </div>
                      <span className="text-xs font-mono font-bold text-[var(--text-primary)]">{d.executive_score.toFixed(1)}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-bold ${d.risk_level === 'High' ? 'text-[var(--state-error)]' : d.risk_level === 'Medium' ? 'text-[var(--state-warning)]' : 'text-[var(--state-success)]'}`}>
                      {d.risk_level || 'Low'}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${getPriorityColor(d.priority)}`}>
                      {d.priority}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                      d.status === 'Approved' ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]' :
                      d.status === 'Pending Approval' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)] text-[var(--state-warning)]' :
                      'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]'
                    }`}>
                      {d.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-xs text-[var(--text-secondary)] max-w-xs truncate" title={d.decision_reason}>
                    {d.decision_reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
