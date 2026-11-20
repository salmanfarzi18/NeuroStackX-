'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { Shield, Play, RefreshCw, Loader2, TrendingDown, TrendingUp, AlertTriangle, Package } from 'lucide-react';

export default function InventoryAgentPage() {
  const { success, error: showError } = useToast();
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.agents.inventory.recommendations();
      setRecommendations(data || []);
    } catch (e) { console.warn(e.message || e); }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const result = await api.agents.inventory.run();
      success(`Inventory Agent complete! ${result.products_analyzed || 0} products analyzed.`);
      fetchData();
    } catch (e: any) {
      showError(e.message || 'Agent failed');
    }
    setIsRunning(false);
  };

  const healthColor = (score: number) => {
    if (score >= 80) return 'text-[var(--state-success)]';
    if (score >= 50) return 'text-[var(--state-warning)]';
    return 'text-[var(--state-error)]';
  };

  const avgHealth = recommendations.length
    ? (recommendations.reduce((s, r) => s + (r.inventory_health_score || 0), 0) / recommendations.length).toFixed(1)
    : '—';

  const criticalItems = recommendations.filter(r => (r.inventory_health_score || 0) < 40).length;
  const reorderItems  = recommendations.filter(r => r.recommended_order_quantity > 0).length;
  const totalOrderQty = recommendations.reduce((s, r) => s + (r.recommended_order_quantity || 0), 0);

  return (
    <div className="space-y-8 pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <Shield size={18} className="text-[var(--state-success)]" />
            Inventory Optimization Agent
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Calculates safety stock, reorder points, and optimal order quantities per product.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={fetchData} className="px-3.5 py-2 bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)] rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer">
            <RefreshCw size={12} /> Refresh
          </button>
          <button onClick={handleRun} disabled={isRunning} className="px-4 py-2 bg-[var(--btn-success)] hover:opacity-90 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 disabled:opacity-50 cursor-pointer">
            {isRunning ? <Loader2 size={12} className="animate-spin" /> : <Play size={12} />}
            {isRunning ? 'Running...' : 'Run Agent'}
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Products Analyzed',   value: recommendations.length,  color: 'text-[var(--text-primary)]' },
          { label: 'Avg Health Score',    value: `${avgHealth}%`,          color: 'text-[var(--state-success)]' },
          { label: 'Critical Items',      value: criticalItems,            color: 'text-[var(--state-error)]' },
          { label: 'Units to Reorder',    value: totalOrderQty,            color: 'text-[var(--primary-purple)]' },
        ].map(stat => (
          <div key={stat.label} className="glass-card p-4">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">{stat.label}</span>
            <h4 className={`text-2xl font-black mt-1 font-mono ${stat.color}`}>{stat.value}</h4>
          </div>
        ))}
      </div>

      {/* Recommendations Table */}
      <div className="glass-card p-6">
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
          <Package size={14} className="text-[var(--state-success)]" />
          Inventory Recommendations
        </h3>
        {loading ? (
          <div className="flex h-40 items-center justify-center gap-3">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--state-success)] border-t-transparent"></div>
            <span className="text-xs text-[var(--text-muted)]">Loading...</span>
          </div>
        ) : recommendations.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3">
            <Shield size={32} className="text-[var(--text-muted)] opacity-50" />
            <p className="text-sm text-[var(--text-muted)]">No data yet. Click "Run Agent" to analyze inventory.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-[var(--border-app)] text-left bg-[var(--bg-table-header)]">
                  {['Product', 'Current Stock', 'Forecast Demand', 'Safety Stock', 'Order Qty', 'Health Score', 'Confidence'].map(h => (
                    <th key={h} className="py-3 px-4 text-[10px] uppercase tracking-wider text-[var(--text-secondary)] font-bold whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {recommendations.map((rec: any) => (
                  <tr key={rec.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="py-3 px-4 font-semibold text-[var(--text-primary)]">{rec.product_name}</td>
                    <td className="py-3 px-4 font-mono text-[var(--text-secondary)]">{rec.current_stock}</td>
                    <td className="py-3 px-4 font-mono text-[var(--primary-purple)] font-semibold">{rec.forecast_demand}</td>
                    <td className="py-3 px-4 font-mono text-[var(--state-info)]">{rec.safety_stock}</td>
                    <td className="py-3 px-4">
                      <span className={`font-bold font-mono ${rec.recommended_order_quantity > 0 ? 'text-[var(--state-success)]' : 'text-[var(--text-muted)]'}`}>
                        {rec.recommended_order_quantity > 0 ? `+${rec.recommended_order_quantity}` : '—'}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-1.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-subtle)] rounded-full overflow-hidden w-16">
                          <div
                            className={`h-full rounded-full ${(rec.inventory_health_score || 0) >= 80 ? 'bg-[var(--state-success)]' : (rec.inventory_health_score || 0) >= 50 ? 'bg-[var(--state-warning)]' : 'bg-[var(--state-error)]'}`}
                            style={{ width: `${Math.min(100, rec.inventory_health_score || 0)}%` }}
                          />
                        </div>
                        <span className={`font-bold font-mono text-[10px] ${healthColor(rec.inventory_health_score || 0)}`}>
                          {(rec.inventory_health_score || 0).toFixed(0)}%
                        </span>
                      </div>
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
