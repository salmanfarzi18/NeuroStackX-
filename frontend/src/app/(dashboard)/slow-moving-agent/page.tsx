'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { Scale, Play, RefreshCw, Loader2, Tag, BarChart3 } from 'lucide-react';

export default function SlowMovingAgentPage() {
  const { success, error: showError } = useToast();
  const [promotions, setPromotions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isRunning, setIsRunning] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.agents.slowMoving.promotions();
      setPromotions(data || []);
    } catch (e) { console.warn(e.message || e); }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const result = await api.agents.slowMoving.run();
      success(`Slow Moving Agent complete! ${result.suggestions_generated || 0} promotion suggestions generated.`);
      fetchData();
    } catch (e: any) {
      showError(e.message || 'Agent failed');
    }
    setIsRunning(false);
  };

  const typeConfig: Record<string, { label: string; color: string; icon: string }> = {
    clearance:   { label: 'Clearance Sale', color: 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]',       icon: '🔴' },
    bundle:      { label: 'Bundle Deal',    color: 'text-[var(--state-info)] bg-[var(--state-info-bg)] border-[var(--state-info-border)]',         icon: '📦' },
    discount:    { label: 'Discount',       color: 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]', icon: '🏷️' },
    flash_sale:  { label: 'Flash Sale',     color: 'text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border-[var(--border-app)]',   icon: '⚡' },
  };

  const totalUnitsToReduce  = promotions.reduce((s, r) => s + (r.expected_inventory_reduction || 0), 0);
  const clearanceItems      = promotions.filter(r => r.recommendation_type === 'clearance').length;
  const uniqueProducts      = new Set(promotions.map(r => r.product_id)).size;

  return (
    <div className="space-y-8 pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <Scale size={18} className="text-[var(--primary-purple)]" />
            Slow Moving Product Agent
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Identifies dead stock and slow-moving products, generates promotion and clearance strategies.</p>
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
          { label: 'Products Flagged',      value: uniqueProducts,        color: 'text-[var(--state-info)]' },
          { label: 'Promotion Suggestions', value: promotions.length,     color: 'text-[var(--text-primary)]' },
          { label: 'Clearance Alerts',      value: clearanceItems,        color: 'text-[var(--state-error)]' },
          { label: 'Units to Reduce',       value: totalUnitsToReduce,    color: 'text-[var(--state-warning)]' },
        ].map(stat => (
          <div key={stat.label} className="glass-card p-4">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">{stat.label}</span>
            <h4 className={`text-2xl font-black mt-1 font-mono ${stat.color}`}>{stat.value}</h4>
          </div>
        ))}
      </div>

      {/* Promotions List */}
      <div className="glass-card p-6">
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
          <Tag size={14} className="text-[var(--primary-purple)]" />
          Promotion Recommendations
        </h3>
        {loading ? (
          <div className="flex h-40 items-center justify-center gap-3">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : promotions.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-3">
            <Scale size={32} className="text-[var(--text-muted)] opacity-50" />
            <p className="text-sm text-[var(--text-muted)]">No slow-moving products detected. Click "Run Agent" to analyze.</p>
            <p className="text-xs text-[var(--text-secondary)]">Agent only flags products with &lt;5 sales in 30 days and stock &gt; 15 units.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {promotions.map((promo: any) => {
              const meta = typeConfig[promo.recommendation_type] || { label: promo.recommendation_type, color: 'text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)] border-[var(--border-app)]', icon: '📋' };
              return (
                <div key={promo.id} className="bg-[var(--bg-surface-elevated)] rounded-xl p-5 border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 transition-all">
                  <div className="flex flex-col md:flex-row md:items-start justify-between gap-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-lg">{meta.icon}</span>
                        <span className="text-xs font-bold text-[var(--text-primary)]">{promo.product_name}</span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${meta.color}`}>
                          {meta.label}
                        </span>
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] leading-relaxed mb-3">{promo.recommendation_text}</p>
                      <div className="flex items-center gap-4 text-[10px] text-[var(--text-muted)]">
                        <span>Expected reduction: <span className="text-[var(--state-warning)] font-bold">{promo.expected_inventory_reduction} units</span></span>
                        <span>Confidence: <span className="text-[var(--primary-purple)] font-bold">{((promo.confidence_score || 0) * 100).toFixed(0)}%</span></span>
                      </div>
                    </div>
                    {/* Inventory reduction bar */}
                    <div className="flex flex-col items-center gap-1 shrink-0">
                      <div className="w-16 h-16 relative">
                        <svg className="w-16 h-16 -rotate-90" viewBox="0 0 36 36">
                          <circle cx="18" cy="18" r="15" fill="none" stroke="var(--border-app)" strokeWidth="3" />
                          <circle
                            cx="18" cy="18" r="15" fill="none"
                            stroke="var(--primary-purple)"
                            strokeWidth="3"
                            strokeDasharray={`${Math.min(94.2, (promo.expected_inventory_reduction || 0) / 200 * 94.2)} 94.2`}
                          />
                        </svg>
                        <span className="absolute inset-0 flex items-center justify-center text-[10px] font-bold text-[var(--primary-purple)]">
                          -{promo.expected_inventory_reduction}
                        </span>
                      </div>
                      <span className="text-[8px] text-[var(--text-muted)]">units</span>
                    </div>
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
