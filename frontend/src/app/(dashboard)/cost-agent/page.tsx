'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { DollarSign, Play, RefreshCw, Loader2, TrendingDown, Wallet } from 'lucide-react';

export default function CostAgentPage() {
  const { success, error: showError } = useToast();
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.agents.cost.recommendations();
      setRecommendations(data || []);
    } catch (e) { console.warn(e.message || e); }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const result = await api.agents.cost.run();
      success(`Cost Agent complete! ${result.products_analyzed || 0} products analyzed.`);
      fetchData();
    } catch (e: any) {
      showError(e.message || 'Agent failed');
    }
    setIsRunning(false);
  };

  const totalSavings = recommendations.reduce((s, r) => s + (r.estimated_savings || 0), 0);
  const totalCost    = recommendations.reduce((s, r) => s + (r.procurement_cost || 0), 0);
  const overBudget   = recommendations.filter(r => r.budget_status?.includes('Over')).length;
  const avgConf      = recommendations.length
    ? (recommendations.reduce((s, r) => s + (r.confidence_score || 0), 0) / recommendations.length * 100).toFixed(0)
    : '—';

  const budgetColor = (status: string) => {
    if (status?.includes('Significantly')) return 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]';
    if (status?.includes('Over'))          return 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]';
    if (status?.includes('Well'))          return 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]';
    return 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]';
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <DollarSign size={18} className="text-[var(--state-error)]" />
            Cost Optimization Agent
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Evaluates procurement costs, compares supplier pricing, and identifies savings opportunities.</p>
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
          { label: 'Total Procurement Cost', value: `₹${totalCost.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, color: 'text-[var(--text-primary)]' },
          { label: 'Estimated Savings',       value: `₹${totalSavings.toFixed(2)}`,                                                                    color: 'text-[var(--state-success)]' },
          { label: 'Over Budget Items',        value: overBudget,                                                                                       color: overBudget > 0 ? 'text-[var(--state-error)]' : 'text-[var(--state-success)]' },
          { label: 'Avg Confidence',           value: `${avgConf}%`,                                                                                   color: 'text-[var(--primary-purple)]' },
        ].map(stat => (
          <div key={stat.label} className="glass-card p-4">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">{stat.label}</span>
            <h4 className={`text-xl font-black mt-1 font-mono ${stat.color}`}>{stat.value}</h4>
          </div>
        ))}
      </div>

      {/* Table */}
      <div className="glass-card p-6">
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
          <Wallet size={14} className="text-[var(--primary-purple)]" />
          Cost Recommendations
        </h3>
        {loading ? (
          <div className="flex h-40 items-center justify-center gap-3">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : recommendations.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3">
            <DollarSign size={32} className="text-[var(--text-muted)] opacity-50" />
            <p className="text-sm text-[var(--text-muted)]">No data yet. Click "Run Agent" to analyze costs.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-[var(--border-app)] bg-[var(--bg-table-header)] text-left">
                  {['Product', 'Selected Supplier', 'Procurement Cost', 'Est. Savings', 'Budget Status', 'Confidence'].map(h => (
                    <th key={h} className="py-3 px-4 text-[10px] uppercase tracking-wider text-[var(--text-secondary)] font-bold whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {recommendations.map((rec: any) => (
                  <tr key={rec.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="py-3 px-4 font-semibold text-[var(--text-primary)]">{rec.product_name}</td>
                    <td className="py-3 px-4 text-[var(--text-secondary)] max-w-[180px] truncate">{rec.selected_supplier || '—'}</td>
                    <td className="py-3 px-4 font-bold font-mono text-[var(--text-primary)]">₹{(rec.procurement_cost || 0).toFixed(2)}</td>
                    <td className="py-3 px-4 font-bold font-mono">
                      <span className={rec.estimated_savings > 0 ? 'text-[var(--state-success)]' : 'text-[var(--text-muted)]'}>
                        {rec.estimated_savings > 0 ? `₹${rec.estimated_savings.toFixed(2)}` : '—'}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${budgetColor(rec.budget_status)}`}>
                        {rec.budget_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-[var(--text-secondary)] font-mono">
                      {((rec.confidence_score || 0) * 100).toFixed(0)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
