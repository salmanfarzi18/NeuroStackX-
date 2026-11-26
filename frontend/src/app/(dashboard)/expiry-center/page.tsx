'use client';

import { useState, useEffect } from 'react';
import { useAuthStore } from '../../../store/auth';
import { 
  AlertTriangle, CheckCircle, Clock, ShieldAlert, AlertOctagon, TrendingDown,
  RefreshCw, FileText
} from 'lucide-react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';

export default function ExpiryCenter() {
  const { user } = useAuthStore();
  const { success, error: showError } = useToast();
  
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  
  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [assessRes, statsRes] = await Promise.all([
        api.agents.expiry.assessments(),
        api.agents.expiry.statistics().catch(() => null)
      ]);
      setAssessments(assessRes || []);
      setStats(statsRes || null);
    } catch (error: any) {
      console.warn(error.message || error);
      showError('Failed to fetch expiry data');
    } finally {
      setLoading(false);
    }
  };

  const runAgent = async () => {
    if (user?.role === 'staff') {
      showError('Staff do not have permission to run agents');
      return;
    }
    
    try {
      setRunning(true);
      const res = await api.agents.expiry.run();
      success(res?.message || 'Expiry assessment completed');
      await fetchData();
    } catch (error: any) {
      console.warn(error.message || error);
      showError('Failed to run agent');
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
      </div>
    );
  }

  // Derived lists
  const criticalList = assessments.filter(a => a.risk_level === 'CRITICAL');
  const emergencyList = assessments.filter(a => a.risk_level === 'EMERGENCY');
  const expiredList = assessments.filter(a => a.risk_level === 'EXPIRED');

  // Priority Distribution
  const priorityCounts = {
    P1: assessments.filter(a => a.priority_level === 'P1').length,
    P2: assessments.filter(a => a.priority_level === 'P2').length,
    P3: assessments.filter(a => a.priority_level === 'P3').length,
    P4: assessments.filter(a => a.priority_level === 'P4').length,
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-2xl font-bold text-[var(--text-primary)] tracking-tight">Expiry Intelligence Center</h2>
          <p className="text-[var(--text-secondary)] text-sm mt-1">AI-driven expiry tracking and financial risk mitigation</p>
        </div>
        <button
          onClick={runAgent}
          disabled={running || user?.role === 'staff'}
          className="px-4 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white font-medium rounded-lg shadow-xs flex items-center gap-2 transition-colors disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed"
        >
          {running ? <RefreshCw className="animate-spin" size={18} /> : <ShieldAlert size={18} />}
          {running ? 'Running Assessment...' : 'Run Agent Manually'}
        </button>
      </div>

      {/* STATISTICS CARDS */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-panel p-5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-error)]">
            <AlertOctagon size={64} />
          </div>
          <div className="text-sm font-semibold text-[var(--text-secondary)] mb-1 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[var(--state-error)] animate-pulse"></span>
            Critical / Emergency
          </div>
          <div className="text-3xl font-bold text-[var(--text-primary)]">
            {stats ? (stats.critical_batches + stats.emergency_batches) : 0}
          </div>
          <div className="text-xs text-[var(--text-muted)] mt-2">Batches requiring immediate attention</div>
        </div>
        
        <div className="glass-panel p-5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-error)]">
            <TrendingDown size={64} />
          </div>
          <div className="text-sm font-semibold text-[var(--text-secondary)] mb-1">Estimated Loss</div>
          <div className="text-3xl font-bold text-[var(--state-error)]">
            ${stats ? stats.estimated_loss.toFixed(2) : '0.00'}
          </div>
          <div className="text-xs text-[var(--text-muted)] mt-2">Total financial risk value</div>
        </div>

        <div className="glass-panel p-5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-success)]">
            <RefreshCw size={64} />
          </div>
          <div className="text-sm font-semibold text-[var(--text-secondary)] mb-1">Expected Recovery</div>
          <div className="text-3xl font-bold text-[var(--state-success)]">
            ${stats ? stats.estimated_recovery.toFixed(2) : '0.00'}
          </div>
          <div className="text-xs text-[var(--text-muted)] mt-2">Value recoverable via promotion</div>
        </div>

        <div className="glass-panel p-5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--text-muted)]">
            <Clock size={64} />
          </div>
          <div className="text-sm font-semibold text-[var(--text-secondary)] mb-1">Expired Inventory</div>
          <div className="text-3xl font-bold text-[var(--text-primary)]">
            {stats ? stats.expired_batches : 0}
          </div>
          <div className="text-xs text-[var(--text-muted)] mt-2">Batches that must be removed</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* EXPIRY RISK TABLE (Span 2) */}
        <div className="lg:col-span-2 glass-panel rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] overflow-hidden">
          <div className="p-4 border-b border-[var(--border-subtle)] bg-[var(--bg-table-header)] flex items-center justify-between">
            <h3 className="font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <FileText size={18} className="text-[var(--primary-purple)]" />
              Active Expiry Assessments
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-[var(--text-secondary)]">
              <thead className="bg-[var(--bg-table-header)] text-xs uppercase text-[var(--text-secondary)] border-b border-[var(--border-app)]">
                <tr>
                  <th className="px-4 py-3 font-bold">Batch</th>
                  <th className="px-4 py-3 font-bold">Days Left</th>
                  <th className="px-4 py-3 font-bold">Risk Level</th>
                  <th className="px-4 py-3 font-bold">Priority</th>
                  <th className="px-4 py-3 font-bold text-right">Est. Loss</th>
                  <th className="px-4 py-3 font-bold">Recommendation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {assessments.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-[var(--text-muted)]">
                      No expiry assessments found. Run the agent.
                    </td>
                  </tr>
                ) : (
                  assessments.map((a: any) => (
                    <tr key={a.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="px-4 py-3 font-semibold text-[var(--text-primary)]">{a.batch_number}</td>
                      <td className="px-4 py-3 text-[var(--text-primary)]">{a.days_remaining}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-1 rounded text-[10px] font-bold uppercase tracking-wider border ${
                          a.risk_level === 'EXPIRED' ? 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]' :
                          a.risk_level === 'EMERGENCY' || a.risk_level === 'CRITICAL' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]' :
                          a.risk_level === 'HIGH' || a.risk_level === 'MEDIUM' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]' :
                          'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]'
                        }`}>
                          {a.risk_level}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`font-bold ${a.priority_level === 'P1' ? 'text-[var(--state-error)]' : a.priority_level === 'P2' ? 'text-[var(--state-warning)]' : 'text-[var(--text-secondary)]'}`}>
                          {a.priority_level}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right text-[var(--state-error)] font-mono font-semibold">₹{a.estimated_loss.toFixed(2)}</td>
                      <td className="px-4 py-3 text-xs text-[var(--text-secondary)] max-w-[200px] truncate" title={a.recommendation}>
                        {a.action_required}: {a.recommendation}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* PRIORITY & CRITICAL LIST (Span 1) */}
        <div className="space-y-6">
          {/* Priority Distribution Chart Widget */}
          <div className="glass-panel rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] p-4">
            <h3 className="font-semibold text-[var(--text-primary)] mb-4 text-sm">Priority Distribution</h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--text-secondary)]">P1 (Emergency/Expired)</span>
                <span className="text-sm font-bold text-[var(--state-error)]">{priorityCounts.P1}</span>
              </div>
              <div className="w-full bg-[var(--bg-surface-elevated)] rounded-full h-1.5">
                <div className="bg-[var(--state-error)] h-1.5 rounded-full" style={{ width: `${Math.min(100, (priorityCounts.P1 / (assessments.length || 1)) * 100)}%` }}></div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--text-secondary)]">P2 (Critical)</span>
                <span className="text-sm font-bold text-[var(--state-warning)]">{priorityCounts.P2}</span>
              </div>
              <div className="w-full bg-[var(--bg-surface-elevated)] rounded-full h-1.5">
                <div className="bg-[var(--state-warning)] h-1.5 rounded-full" style={{ width: `${Math.min(100, (priorityCounts.P2 / (assessments.length || 1)) * 100)}%` }}></div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--text-secondary)]">P3 (High)</span>
                <span className="text-sm font-bold text-[var(--state-warning)]">{priorityCounts.P3}</span>
              </div>
              <div className="w-full bg-[var(--bg-surface-elevated)] rounded-full h-1.5">
                <div className="bg-[var(--state-warning)] h-1.5 rounded-full" style={{ width: `${Math.min(100, (priorityCounts.P3 / (assessments.length || 1)) * 100)}%` }}></div>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--text-secondary)]">P4 (Med/Low)</span>
                <span className="text-sm font-bold text-[var(--state-success)]">{priorityCounts.P4}</span>
              </div>
              <div className="w-full bg-[var(--bg-surface-elevated)] rounded-full h-1.5">
                <div className="bg-[var(--state-success)] h-1.5 rounded-full" style={{ width: `${Math.min(100, (priorityCounts.P4 / (assessments.length || 1)) * 100)}%` }}></div>
              </div>
            </div>
          </div>

          {/* Emergency & Expired List */}
          <div className="glass-panel rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] p-4">
            <h3 className="font-semibold text-[var(--text-primary)] mb-4 text-sm flex items-center gap-2">
              <AlertTriangle size={16} className="text-[var(--state-error)]" />
              Action Required (Emergency/Expired)
            </h3>
            <div className="space-y-3 max-h-[300px] overflow-y-auto pr-1">
              {[...emergencyList, ...expiredList].length === 0 ? (
                <div className="text-xs text-[var(--text-muted)] py-2">No emergency or expired batches.</div>
              ) : (
                [...emergencyList, ...expiredList].map((a) => (
                  <div key={a.id} className="p-3 rounded bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] hover:border-[var(--state-error-border)] transition-colors">
                    <div className="flex justify-between items-start">
                      <span className="font-semibold text-[var(--text-primary)] text-sm">{a.batch_number}</span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded uppercase font-bold ${
                        a.risk_level === 'EXPIRED' ? 'bg-[var(--bg-card)] text-[var(--text-secondary)] border border-[var(--border-app)]' : 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]'
                      }`}>
                        {a.risk_level}
                      </span>
                    </div>
                    <div className="mt-2 text-xs text-[var(--text-secondary)]">
                      <span className="font-semibold text-[var(--state-error)]">Action:</span> {a.action_required}
                    </div>
                    <div className="text-[11px] text-[var(--text-muted)] mt-1">Loss: ${a.estimated_loss.toFixed(2)}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

    </div>
  );
}
