'use client';

import { useState, useEffect } from 'react';
import { api } from '@/lib/api';
import { 
  ShieldAlert, Zap, Activity, BrainCircuit, Play,
  TrendingDown, ShoppingCart, DollarSign, Info, X
} from 'lucide-react';

export default function ProcurementCenter() {
  const [plans, setPlans] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState<any | null>(null);
  const [explanation, setExplanation] = useState<any | null>(null);
  const [explaining, setExplaining] = useState(false);

  useEffect(() => {
    fetchPlans();
  }, []);

  const fetchPlans = async () => {
    setLoading(true);
    try {
      const data = await api.agents.procurement.plans();
      setPlans(data || []);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  const runProcurementAgent = async () => {
    setRunning(true);
    try {
      await api.agents.procurement.run();
      await fetchPlans();
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setRunning(false);
    }
  };

  const handleExplain = async (plan: any) => {
    setSelectedPlan(plan);
    setExplanation(null);
    setExplaining(true);
    try {
      const result = await api.agents.assistant.explainProcurement(plan.id);
      setExplanation(result);
    } catch (e: any) {
      console.warn(e.message || e);
      setExplanation({ 
        text: 'Could not fetch explanation details. Check if the LLM backend is offline.', 
        sources: ['Offline Cache'], 
        confidence_score: 0.5 
      });
    } finally {
      setExplaining(false);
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

  const getRiskColor = (r: string) => {
    switch(r) {
      case 'Critical':
      case 'High': return 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]';
      case 'Medium': return 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]';
      default: return 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]';
    }
  };

  const totalCost = plans.reduce((acc, p) => acc + p.expected_cost, 0);
  const totalSavings = plans.reduce((acc, p) => acc + (p.expected_savings || 0), 0);
  const activeOrders = plans.length;
  const highRiskOrders = plans.filter(p => p.procurement_risk === 'High' || p.procurement_risk === 'Critical').length;

  if (loading && !running && plans.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <ShoppingCart size={18} />
            </div>
            <span>Autonomous Procurement Center</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Converts approved executive decisions into optimized supplier procurement requests.
          </p>
        </div>
        <button
          onClick={runProcurementAgent}
          disabled={running}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm transition-all ${
            running ? 'bg-[var(--btn-primary)]/60 text-white cursor-wait' : 'bg-[var(--btn-primary)] hover:opacity-90 text-white'
          }`}
        >
          {running ? <Activity size={16} className="animate-spin" /> : <Play size={16} />}
          <span>{running ? 'Processing Decisions...' : 'Process Approved Decisions'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 rounded-xl">
              <ShoppingCart size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Active Plans</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{activeOrders}</div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] rounded-xl">
              <DollarSign size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Expected Cost</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">
                ${totalCost.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
              </div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)] rounded-xl">
              <TrendingDown size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Expected Savings</div>
              <div className="text-2xl font-black text-[var(--state-success)] font-mono mt-0.5">
                ${totalSavings.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
              </div>
            </div>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center gap-3.5">
            <div className="p-2.5 bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] rounded-xl">
              <ShieldAlert size={20} />
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">High Risk Shipments</div>
              <div className="text-2xl font-black text-[var(--text-primary)] font-mono mt-0.5">{highRiskOrders}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="px-6 py-4 border-b border-[var(--border-subtle)]">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
            <ShoppingCart size={16} className="text-[var(--primary-purple)]" />
            <span>Generated Procurement Plans</span>
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead className="bg-[var(--bg-table-header)] text-[var(--text-secondary)] font-bold uppercase tracking-wider border-b border-[var(--border-app)]">
              <tr>
                <th className="px-6 py-3.5">Product</th>
                <th className="px-6 py-3.5">Selected Supplier</th>
                <th className="px-6 py-3.5">Quantity</th>
                <th className="px-6 py-3.5">Est. Cost</th>
                <th className="px-6 py-3.5">Savings</th>
                <th className="px-6 py-3.5">Est. Delivery</th>
                <th className="px-6 py-3.5">Risk</th>
                <th className="px-6 py-3.5">Priority</th>
                <th className="px-6 py-3.5 text-center">AI Explain</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
              {plans.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-6 py-10 text-center text-[var(--text-muted)]">
                    No active procurement plans generated. Make sure executive decisions are &apos;Approved&apos; to run procurement generation.
                  </td>
                </tr>
              ) : (
                plans.map((p) => (
                  <tr key={p.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="px-6 py-4 font-semibold text-[var(--text-primary)]">{p.product_name}</td>
                    <td className="px-6 py-4 text-[var(--text-secondary)]">{p.supplier_name}</td>
                    <td className="px-6 py-4 text-[var(--text-primary)] font-semibold font-mono">{p.quantity}</td>
                    <td className="px-6 py-4 text-[var(--text-primary)] font-mono">${p.expected_cost.toFixed(2)}</td>
                    <td className="px-6 py-4 text-[var(--state-success)] font-semibold font-mono">
                      {p.expected_savings > 0 ? `$${p.expected_savings.toFixed(2)}` : '-'}
                    </td>
                    <td className="px-6 py-4 text-[var(--text-secondary)] font-mono">
                      {p.expected_delivery_date ? new Date(p.expected_delivery_date).toLocaleDateString() : 'Immediate'}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${getRiskColor(p.procurement_risk)}`}>
                        {p.procurement_risk}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${getPriorityColor(p.priority)}`}>
                        {p.priority}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-center">
                      <button
                        onClick={() => handleExplain(p)}
                        className="px-2.5 py-1 bg-[var(--primary-purple-subtle)] hover:opacity-80 border border-[var(--primary-purple)]/25 rounded-lg text-[var(--primary-purple)] transition-all inline-flex items-center gap-1 cursor-pointer font-semibold"
                        title="Explain with AI"
                      >
                        <Zap size={13} />
                        <span className="text-[11px]">Explain</span>
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal Dialog for RAG Explanation */}
      {selectedPlan && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-[var(--bg-modal)] border border-[var(--border-app)] w-full max-w-2xl rounded-2xl overflow-hidden shadow-2xl flex flex-col max-h-[85vh]">
            <div className="px-6 py-4 border-b border-[var(--border-app)] flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-[var(--text-primary)] flex items-center gap-2">
                  <BrainCircuit className="text-[var(--primary-purple)]" size={20} />
                  AI RAG Procurement Explanation
                </h3>
                <p className="text-xs text-[var(--text-secondary)] mt-0.5">Explaining procurement for {selectedPlan.product_name}</p>
              </div>
              <button
                onClick={() => setSelectedPlan(null)}
                className="text-[var(--text-muted)] hover:text-[var(--text-primary)] p-1 hover:bg-[var(--bg-hover)] rounded-lg transition-all cursor-pointer"
                aria-label="Close modal"
              >
                <X size={18} />
              </button>
            </div>
            
            <div className="p-6 overflow-y-auto space-y-4 flex-1">
              {explaining ? (
                <div className="py-12 flex flex-col items-center justify-center space-y-3">
                  <div className="w-10 h-10 border-4 border-[var(--primary-purple)] border-t-transparent rounded-full animate-spin"></div>
                  <p className="text-xs text-[var(--text-secondary)]">Consulting RAG database records & generating explanation...</p>
                </div>
              ) : (
                explanation && (
                  <div className="space-y-4">
                    <div className="grid grid-cols-3 gap-4 bg-[var(--bg-surface-elevated)] p-4 border border-[var(--border-app)] rounded-xl text-center">
                      <div>
                        <div className="text-[11px] font-bold uppercase text-[var(--text-muted)]">AI Confidence Score</div>
                        <div className="text-lg font-black text-[var(--primary-purple)] font-mono mt-0.5">
                          {Math.round(explanation.confidence_score * 100)}%
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-bold uppercase text-[var(--text-muted)]">Engine Mode</div>
                        <div className="text-xs font-bold text-[var(--text-primary)] mt-1">
                          {explanation.provider || 'Mock Engine'}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] font-bold uppercase text-[var(--text-muted)]">Target Action</div>
                        <div className="text-xs font-bold text-[var(--state-success)] mt-1">
                          Procure {selectedPlan.quantity} Units
                        </div>
                      </div>
                    </div>

                    <div className="text-xs text-[var(--text-primary)] leading-relaxed bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)]">
                      <p className="whitespace-pre-line">{explanation.text}</p>
                    </div>

                    {explanation.sources && explanation.sources.length > 0 && (
                      <div className="border-t border-[var(--border-subtle)] pt-4">
                        <div className="text-[11px] font-bold text-[var(--text-muted)] mb-2 uppercase tracking-wider">
                          Consulted RAG Data Sources:
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {explanation.sources.map((src: string, i: number) => (
                            <span 
                              key={i} 
                              className="px-2.5 py-1 text-xs bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 text-[var(--primary-purple)] rounded-full flex items-center gap-1 font-medium"
                            >
                              <Info size={12} />
                              {src}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )
              )}
            </div>

            <div className="px-6 py-4 border-t border-[var(--border-app)] flex justify-end">
              <button
                onClick={() => setSelectedPlan(null)}
                className="px-4 py-2 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-xl transition-all text-xs font-bold cursor-pointer"
              >
                Close Explanation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
