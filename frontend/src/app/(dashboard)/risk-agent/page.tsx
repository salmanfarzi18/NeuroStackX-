'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { AlertTriangle, Play, RefreshCw, Loader2, ShieldAlert } from 'lucide-react';

export default function RiskAgentPage() {
  const { success, error: showError } = useToast();
  const [assessments, setAssessments] = useState<any[]>([]);
  const [matrix, setMatrix] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [ass, mat] = await Promise.allSettled([
        api.agents.risk.assessments(),
        api.agents.risk.matrix(),
      ]);
      setAssessments(ass.status === 'fulfilled' ? ass.value || [] : []);
      setMatrix(mat.status === 'fulfilled' ? mat.value || [] : []);
    } catch (e) { console.warn(e.message || e); }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const result = await api.agents.risk.run();
      success(`Risk Agent complete! ${result.assessments_generated || 0} assessments generated.`);
      fetchData();
    } catch (e: any) {
      showError(e.message || 'Agent failed');
    }
    setIsRunning(false);
  };

  const criticalCount = assessments.filter(r => r.risk_level === 'Critical').length;
  const highCount     = assessments.filter(r => r.risk_level === 'High').length;
  const medCount      = assessments.filter(r => r.risk_level === 'Medium').length;
  const avgRiskScore  = assessments.length
    ? (assessments.reduce((s, r) => s + (r.risk_score || 0), 0) / assessments.length * 100).toFixed(0)
    : '—';

  const riskLevelColor = (level: string) => {
    switch (level) {
      case 'Critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      case 'High':
      case 'Medium':   return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
      default:         return 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]';
    }
  };

  const riskTypeIcon: Record<string, string> = {
    stockout: '📉',
    overstock: '📦',
    supplier_delay: '🚚',
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <AlertTriangle size={18} className="text-[var(--state-warning)]" />
            Risk Detection Agent
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Detects stockout, overstock, and supplier delay risks with AI-powered mitigation plans.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={fetchData} className="px-3.5 py-2 bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)] rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer">
            <RefreshCw size={12} /> Refresh
          </button>
          <button onClick={handleRun} disabled={isRunning} className="px-4 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 disabled:opacity-50 cursor-pointer">
            {isRunning ? <Loader2 size={12} className="animate-spin" /> : <Play size={12} />}
            {isRunning ? 'Running...' : 'Run Agent'}
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Critical Risks',  value: criticalCount,   color: 'text-[var(--state-error)]' },
          { label: 'High Risks',      value: highCount,       color: 'text-[var(--state-warning)]' },
          { label: 'Medium Risks',    value: medCount,        color: 'text-[var(--state-warning)]' },
          { label: 'Avg Risk Score',  value: `${avgRiskScore}%`, color: 'text-[var(--primary-purple)]' },
        ].map(stat => (
          <div key={stat.label} className="glass-card p-4">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">{stat.label}</span>
            <h4 className={`text-2xl font-black mt-1 font-mono ${stat.color}`}>{stat.value}</h4>
          </div>
        ))}
      </div>

      {/* Risk Matrix Summary */}
      {matrix.length > 0 && (
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
            <ShieldAlert size={14} className="text-[var(--state-warning)]" />
            Risk Matrix Summary
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            {matrix.map((item: any, idx: number) => (
              <div key={idx} className={`rounded-xl p-4 text-center border ${riskLevelColor(item.risk_level)}`}>
                <div className="text-lg mb-1">{riskTypeIcon[item.risk_type] || '⚠️'}</div>
                <p className="text-xl font-black font-mono">{item.count}</p>
                <p className="text-[9px] uppercase font-bold mt-0.5 opacity-90">{item.risk_type?.replace('_', ' ')}</p>
                <p className="text-[9px] font-bold mt-0.5">{item.risk_level}</p>
                <p className="text-[9px] opacity-75 mt-0.5">Avg: {(item.avg_score * 100).toFixed(0)}%</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Assessments Table */}
      <div className="glass-card p-6">
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
          <AlertTriangle size={14} className="text-[var(--state-warning)]" />
          Detailed Risk Assessments
        </h3>
        {loading ? (
          <div className="flex h-40 items-center justify-center gap-3">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : assessments.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3">
            <AlertTriangle size={32} className="text-[var(--text-muted)] opacity-50" />
            <p className="text-sm text-[var(--text-muted)]">No data yet. Click "Run Agent" to assess risks.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {assessments
              .sort((a, b) => b.risk_score - a.risk_score)
              .map((rec: any) => (
                <div key={rec.id} className={`rounded-xl p-4 border transition-all ${
                  rec.risk_level === 'Critical' ? 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]' :
                  rec.risk_level === 'High' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]' :
                  'bg-[var(--bg-surface-elevated)] border-[var(--border-app)]'
                }`}>
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex items-start gap-3 flex-1">
                      <span className="text-xl">{riskTypeIcon[rec.risk_type] || '⚠️'}</span>
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-bold text-[var(--text-primary)]">{rec.product_name}</span>
                          <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full border ${riskLevelColor(rec.risk_level)}`}>
                            {rec.risk_level}
                          </span>
                          <span className="text-[9px] text-[var(--text-secondary)] uppercase font-semibold">{rec.risk_type?.replace('_', ' ')}</span>
                        </div>
                        <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">{rec.mitigation_plan}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <div className="text-center">
                        <div className="relative w-10 h-10">
                          <svg className="w-10 h-10 -rotate-90" viewBox="0 0 36 36">
                            <circle cx="18" cy="18" r="15" fill="none" stroke="var(--border-app)" strokeWidth="3" />
                            <circle
                              cx="18" cy="18" r="15" fill="none"
                              stroke={rec.risk_level === 'Critical' ? '#ef4444' : rec.risk_level === 'High' ? '#f97316' : rec.risk_level === 'Medium' ? '#eab308' : '#6b7280'}
                              strokeWidth="3"
                              strokeDasharray={`${(rec.risk_score || 0) * 94.2} 94.2`}
                            />
                          </svg>
                          <span className="absolute inset-0 flex items-center justify-center text-[9px] font-bold text-[var(--text-primary)]">
                            {Math.round((rec.risk_score || 0) * 100)}%
                          </span>
                        </div>
                        <span className="text-[8px] text-[var(--text-muted)] block mt-0.5">Risk Score</span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
          </div>
        )}
      </div>
    </div>
  );
}
