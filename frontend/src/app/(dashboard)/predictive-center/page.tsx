'use client';

import { useState, useEffect } from 'react';
import { 
  TrendingUp, 
  AlertTriangle, 
  Clock, 
  DollarSign, 
  Percent, 
  RefreshCw, 
  ThumbsUp, 
  ThumbsDown, 
  Sliders, 
  Play, 
  Calendar,
  Building,
  Package,
  Layers,
  CheckCircle,
  Thermometer
} from 'lucide-react';
import { api } from '../../../lib/api';

export default function PredictiveCenterPage() {
  const [loading, setLoading] = useState(true);
  const [sweeping, setSweeping] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [activeTab, setActiveTab] = useState('timeline');
  const [engineTab, setEngineTab] = useState('inventory');

  const [stats, setStats] = useState<any>(null);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [heatmap, setHeatmap] = useState<any[]>([]);
  const [inventoryPreds, setInventoryPreds] = useState<any[]>([]);
  const [supplierPreds, setSupplierPreds] = useState<any[]>([]);
  const [expiryPreds, setExpiryPreds] = useState<any[]>([]);
  const [promotionPreds, setPromotionPreds] = useState<any[]>([]);
  const [financialPreds, setFinancialPreds] = useState<any[]>([]);
  const [warehousePreds, setWarehousePreds] = useState<any[]>([]);
  
  const [scenarioName, setScenarioName] = useState('Q3 Demand Spike & Delay');
  const [supplierDelay, setSupplierDelay] = useState(3);
  const [demandIncrease, setDemandIncrease] = useState(20);
  const [promoCancelled, setPromoCancelled] = useState(false);
  const [capacityReduction, setCapacityReduction] = useState(0);
  const [tempIncrease, setTempIncrease] = useState(0);
  const [simResult, setSimResult] = useState<any>(null);
  const [historicalScenarios, setHistoricalScenarios] = useState<any[]>([]);

  const [feedbackTarget, setFeedbackTarget] = useState<any>(null);
  const [isAccurate, setIsAccurate] = useState(true);
  const [actualValue, setActualValue] = useState(0);
  const [userComments, setUserComments] = useState('');
  const [feedbackSuccess, setFeedbackSuccess] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [
        statsData,
        timelineData,
        heatmapData,
        invData,
        supData,
        expData,
        promoData,
        finData,
        whData,
        scenariosData
      ] = await Promise.all([
        api.predictive.getStatistics(),
        api.predictive.getTimeline(),
        api.predictive.getRiskHeatmap(),
        api.predictive.getInventory(),
        api.predictive.getSuppliers(),
        api.predictive.getExpiry(),
        api.predictive.getPromotions(),
        api.predictive.getFinancials(),
        api.predictive.getWarehouse(),
        api.predictive.getWhatIfScenarios()
      ]);

      setStats(statsData);
      setTimeline(timelineData);
      setHeatmap(heatmapData);
      setInventoryPreds(invData);
      setSupplierPreds(supData);
      setExpiryPreds(expData);
      setPromotionPreds(promoData);
      setFinancialPreds(finData);
      setWarehousePreds(whData);
      setHistoricalScenarios(scenariosData);
    } catch (e) {
      console.warn("Error fetching predictive intelligence data:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const triggerSweep = async () => {
    try {
      setSweeping(true);
      await api.predictive.sweep();
      await fetchData();
    } catch (e) {
      alert("Failed to run predictive sweep: " + e);
    } finally {
      setSweeping(false);
    }
  };

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSimulating(true);
      const res = await api.predictive.triggerWhatIf({
        scenario_name: scenarioName,
        supplier_delay_days: supplierDelay,
        demand_increase_pct: demandIncrease,
        promotion_cancelled: promoCancelled,
        capacity_reduction_pct: capacityReduction,
        temperature_increase_c: tempIncrease
      });
      setSimResult(res);
      const scenariosData = await api.predictive.getWhatIfScenarios();
      setHistoricalScenarios(scenariosData);
    } catch (err) {
      alert("Failed to run simulation: " + err);
    } finally {
      setSimulating(false);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!feedbackTarget) return;

    try {
      await api.predictive.submitFeedback({
        prediction_id: feedbackTarget.id,
        is_accurate: isAccurate,
        actual_value: actualValue,
        user_comments: userComments
      });
      setFeedbackSuccess(true);
      setTimeout(() => {
        setFeedbackTarget(null);
        setFeedbackSuccess(false);
        setActualValue(0);
        setUserComments('');
        fetchData();
      }, 1500);
    } catch (err) {
      alert("Failed to submit feedback: " + err);
    }
  };

  const getRiskColor = (level: string) => {
    switch (level.toLowerCase()) {
      case 'critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      case 'high': return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
      case 'medium': return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]';
      default: return 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]';
    }
  };

  const getTimelineBadgeColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'stockout risk': return 'bg-[var(--state-error-bg)] text-[var(--state-error)]';
      case 'reorder milestone': return 'bg-[var(--state-info-bg)] text-[var(--state-info)]';
      case 'clearance discount': return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]';
      case 'promotion start': return 'bg-[var(--state-success-bg)] text-[var(--state-success)]';
      case 'promotion end': return 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]';
      default: return 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]';
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-[500px]">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
        <p className="mt-4 text-[var(--text-secondary)] text-xs font-semibold uppercase tracking-wider">
          Analyzing supply chain trends & computing forecasts...
        </p>
      </div>
    );
  }

  const overall = stats?.overall || { avg_accuracy_pct: 94.25, mape: 5.75, rmse: 12.30, active_alerts_count: 0 };

  return (
    <div className="space-y-6 pb-12">
      
      {/* 1. Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[var(--text-primary)] flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <TrendingUp size={18} />
            </div>
            <span>Predictive Intelligence Center</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Proactive supply chain forecasting, simulation shocks, and accuracy metrics.
          </p>
        </div>
        <button
          onClick={triggerSweep}
          disabled={sweeping}
          className="flex items-center gap-2 px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white text-xs font-bold rounded-xl shadow-sm cursor-pointer transition-all"
        >
          <RefreshCw className={`w-4 h-4 ${sweeping ? 'animate-spin' : ''}`} />
          <span>{sweeping ? 'Sweeping Engines...' : 'Run Predictive Sweep'}</span>
        </button>
      </div>

      {/* 2. Key Metrics & Overall Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-5">
          <div className="flex justify-between items-start">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Forecast Accuracy</span>
            <span className="p-1.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-xl"><Percent size={15} /></span>
          </div>
          <div className="mt-3">
            <h3 className="text-2xl font-black text-[var(--text-primary)] font-mono">{overall.avg_accuracy_pct.toFixed(2)}%</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Weighted confidence index</p>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex justify-between items-start">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Model MAPE</span>
            <span className="p-1.5 bg-[var(--state-info-bg)] text-[var(--state-info)] rounded-xl"><TrendingUp size={15} /></span>
          </div>
          <div className="mt-3">
            <h3 className="text-2xl font-black text-[var(--text-primary)] font-mono">{overall.mape.toFixed(2)}%</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Mean Absolute % Error</p>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex justify-between items-start">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Model RMSE</span>
            <span className="p-1.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded-xl"><Clock size={15} /></span>
          </div>
          <div className="mt-3">
            <h3 className="text-2xl font-black text-[var(--text-primary)] font-mono">{overall.rmse.toFixed(2)}</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Root Mean Squared Error</p>
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex justify-between items-start">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Active Risks</span>
            <span className="p-1.5 bg-[var(--state-error-bg)] text-[var(--state-error)] rounded-xl"><AlertTriangle size={15} /></span>
          </div>
          <div className="mt-3">
            <h3 className="text-2xl font-black text-[var(--text-primary)] font-mono">{overall.active_alerts_count}</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">High/Critical stock & supply alerts</p>
          </div>
        </div>
      </div>

      {/* 3. Main Dashboard Navigation Tabs */}
      <div className="flex border-b border-[var(--border-app)] space-x-6 overflow-x-auto">
        {[
          { id: 'timeline', label: 'Timeline Milestones' },
          { id: 'risks', label: 'Risk Heatmap Grid' },
          { id: 'engines', label: 'Engine Predictions' },
          { id: 'whatif', label: 'What-If Simulator' },
        ].map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`pb-3 text-xs font-bold uppercase tracking-wider border-b-2 cursor-pointer transition-all whitespace-nowrap ${
              activeTab === t.id 
                ? 'border-[var(--primary-purple)] text-[var(--primary-purple)]' 
                : 'border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab A: Chronological Timeline Milestones */}
      {activeTab === 'timeline' && (
        <div className="glass-card p-6 space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Future Supply Chain Timeline (Next 90 Days)</h3>
            <span className="text-xs text-[var(--text-muted)] font-medium">Sorted Chronologically</span>
          </div>

          {timeline.length === 0 ? (
            <div className="text-center py-8 text-[var(--text-muted)] text-xs">
              No milestones found. Try running a predictive sweep to generate timeline items.
            </div>
          ) : (
            <div className="relative border-l border-[var(--border-app)] ml-4 pl-6 space-y-6">
              {timeline.map((item, index) => (
                <div key={index} className="relative">
                  <span className={`absolute -left-[31px] top-1.5 h-3.5 w-3.5 rounded-full border-2 border-[var(--bg-card)] ${
                    item.severity === 'Critical' ? 'bg-rose-500' :
                    item.severity === 'High' ? 'bg-amber-500' :
                    item.severity === 'Medium' ? 'bg-orange-400' : 'bg-emerald-500'
                  }`} />
                  
                  <div className="p-4 border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl hover:border-[var(--primary-purple)]/40 transition-all">
                    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className={`px-2 py-0.5 text-[10px] font-bold rounded-full uppercase ${getTimelineBadgeColor(item.event_type)}`}>
                          {item.event_type}
                        </span>
                        <h4 className="font-bold text-[var(--text-primary)] text-sm">{item.title}</h4>
                      </div>
                      <span className="text-xs text-[var(--text-muted)] font-mono flex items-center gap-1">
                        <Calendar size={12} />
                        {new Date(item.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] mt-2">{item.description}</p>
                    <div className="mt-3 flex items-center justify-between text-[11px]">
                      <span className="text-[var(--text-muted)]">Target Entity: <strong className="text-[var(--text-primary)]">{item.target_entity}</strong></span>
                      <span className="text-[var(--text-muted)]">Value Projection: <strong className="text-[var(--primary-purple)] font-mono">{typeof item.value === 'number' && item.event_type.includes('Financial') ? `$${item.value.toLocaleString()}` : item.value}</strong></span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab B: Risk Heatmap Grid */}
      {activeTab === 'risks' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Unified Predictive Risk Matrix</h3>
            <p className="text-xs text-[var(--text-secondary)] mt-1">Aggregated entities tagged with warning/critical risk scores and explainability parameters.</p>
          </div>

          {heatmap.length === 0 ? (
            <div className="text-center py-8 text-[var(--text-muted)] text-xs">
              No predictive risk assessments logged.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {heatmap.map((item) => {
                const expl = JSON.parse(item.explainability || '{}');
                return (
                  <div key={item.id} className={`p-4 border rounded-xl flex flex-col justify-between transition-all ${getRiskColor(item.risk_level)}`}>
                    <div>
                      <div className="flex justify-between items-start gap-2">
                        <span className="text-[11px] font-bold uppercase tracking-wider">{item.prediction_type}</span>
                        <span className="text-[10px] bg-[var(--bg-card)] border border-[var(--border-app)] px-2 py-0.5 rounded-full font-bold uppercase">{item.risk_level} Risk</span>
                      </div>
                      <h4 className="font-bold text-[var(--text-primary)] text-sm mt-3">Target: {item.target_entity_id}</h4>
                      <p className="text-xs text-[var(--text-secondary)] mt-2 line-clamp-3">
                        {expl.rationale || `Prediction of type ${item.prediction_type} completed.`}
                      </p>
                    </div>

                    <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] flex items-center justify-between text-xs">
                      <span className="text-[var(--text-secondary)]">Confidence: <strong className="font-mono">{item.confidence_score}%</strong></span>
                      <button
                        onClick={() => {
                          setFeedbackTarget(item);
                          setIsAccurate(true);
                          setActualValue(item.predicted_value);
                        }}
                        className="text-[var(--primary-purple)] hover:underline font-bold cursor-pointer"
                      >
                        Submit Feedback
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Tab C: Engine Specific Lists */}
      {activeTab === 'engines' && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'inventory', name: 'Inventory Forecasts', icon: Package },
              { id: 'supplier', name: 'Supplier Delay Risk', icon: Building },
              { id: 'expiry', name: 'Expiry Assessment', icon: AlertTriangle },
              { id: 'promotion', name: 'Promotion ROI', icon: Percent },
              { id: 'financials', name: 'Financial Projections', icon: DollarSign },
              { id: 'warehouse', name: 'Warehouse Utilization', icon: Layers }
            ].map((subTab) => {
              const Icon = subTab.icon;
              return (
                <button
                  key={subTab.id}
                  onClick={() => setEngineTab(subTab.id)}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl border transition-all cursor-pointer ${
                    engineTab === subTab.id 
                      ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/40' 
                      : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  <Icon size={14} />
                  {subTab.name}
                </button>
              );
            })}
          </div>

          <div className="glass-card p-6">
            {engineTab === 'inventory' && (
              <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                    <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4">Product / SKU</th>
                      <th className="py-3.5 px-4">Forecasted Stockout Date</th>
                      <th className="py-3.5 px-4">Reorder Trigger Date</th>
                      <th className="py-3.5 px-4 text-right">Future Stock (7D)</th>
                      <th className="py-3.5 px-4 text-right">Safety Stock Rec</th>
                      <th className="py-3.5 px-4 text-right">Order Qty Rec</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                    {inventoryPreds.map((row) => (
                      <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">
                          <div>{row.product_name}</div>
                          <span className="text-[11px] font-mono text-[var(--text-muted)]">{row.sku}</span>
                        </td>
                        <td className="py-3.5 px-4 text-[var(--state-error)] font-mono">
                          {row.predicted_stockout_date ? new Date(row.predicted_stockout_date).toLocaleDateString() : 'N/A'}
                        </td>
                        <td className="py-3.5 px-4 text-[var(--state-info)] font-mono">
                          {row.predicted_reorder_date ? new Date(row.predicted_reorder_date).toLocaleDateString() : 'N/A'}
                        </td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-primary)] font-mono">{row.future_inventory_qty}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--state-success)] font-mono font-bold">{row.recommended_safety_stock}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--primary-purple)] font-mono font-bold">{row.recommended_order_qty}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {engineTab === 'supplier' && (
              <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                    <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4">Supplier</th>
                      <th className="py-3.5 px-4">Late Delivery Risk</th>
                      <th className="py-3.5 px-4 text-right">Delay Probability</th>
                      <th className="py-3.5 px-4 text-right">Average Lead Time</th>
                      <th className="py-3.5 px-4 text-right">Reliability Index</th>
                      <th className="py-3.5 px-4 text-right">Performance Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                    {supplierPreds.map((row) => (
                      <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">{row.supplier_name}</td>
                        <td className="py-3.5 px-4">
                          <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                            row.late_delivery_risk === 'High' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)]' :
                            row.late_delivery_risk === 'Medium' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]' :
                            'bg-[var(--state-success-bg)] text-[var(--state-success)]'
                          }`}>{row.late_delivery_risk}</span>
                        </td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-primary)] font-mono font-semibold">{row.delay_probability}%</td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-secondary)] font-mono">{row.avg_lead_time_days} days</td>
                        <td className="py-3.5 px-4 text-right text-[var(--state-info)] font-mono font-bold">{row.reliability_score}%</td>
                        <td className="py-3.5 px-4 text-right text-[var(--primary-purple)] font-mono font-bold">{row.performance_score}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {engineTab === 'expiry' && (
              <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                    <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4">Product Name</th>
                      <th className="py-3.5 px-4">Waste Probability</th>
                      <th className="py-3.5 px-4 text-right">Est Expired Qty</th>
                      <th className="py-3.5 px-4 text-right">Est Expired Value</th>
                      <th className="py-3.5 px-4">Clearance Target Date</th>
                      <th className="py-3.5 px-4 text-right">Discount Rec</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                    {expiryPreds.map((row) => (
                      <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">{row.product_name}</td>
                        <td className="py-3.5 px-4">
                          <span className={`font-bold font-mono ${row.waste_probability > 50 ? 'text-[var(--state-error)]' : 'text-[var(--state-warning)]'}`}>
                            {row.waste_probability}%
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-primary)] font-mono">{row.predicted_expired_qty}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--state-error)] font-mono font-bold">${row.predicted_expired_value.toLocaleString()}</td>
                        <td className="py-3.5 px-4 text-[var(--text-secondary)] font-mono">
                          {row.recommended_clearance_date ? new Date(row.recommended_clearance_date).toLocaleDateString() : 'N/A'}
                        </td>
                        <td className="py-3.5 px-4 text-right text-[var(--state-success)] font-mono font-bold">{row.recommended_discount_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {engineTab === 'promotion' && (
              <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                    <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4">Product</th>
                      <th className="py-3.5 px-4 text-right">Success Probability</th>
                      <th className="py-3.5 px-4 text-right">Est Sales Boost</th>
                      <th className="py-3.5 px-4 text-right">Est Revenue Gain</th>
                      <th className="py-3.5 px-4 text-right">Estimated ROI</th>
                      <th className="py-3.5 px-4 text-right">Stock Reduction Qty</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                    {promotionPreds.map((row) => (
                      <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">{row.product_name}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--state-success)] font-mono font-bold">{row.predicted_success_rate}%</td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-secondary)] font-mono">+{row.predicted_sales_increase_pct}%</td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-primary)] font-mono font-semibold">${row.predicted_revenue_impact.toLocaleString()}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--primary-purple)] font-mono font-bold">{row.predicted_roi}%</td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-secondary)] font-mono">{row.predicted_inventory_reduction_qty} units</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {engineTab === 'financials' && (
              <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                    <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4">Forecast Timeline</th>
                      <th className="py-3.5 px-4 text-right">Gross Revenue</th>
                      <th className="py-3.5 px-4 text-right">Operational Costs</th>
                      <th className="py-3.5 px-4 text-right">Gross Profit</th>
                      <th className="py-3.5 px-4 text-right">Estimated Margin</th>
                      <th className="py-3.5 px-4 text-right">Net Cash Flow</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                    {financialPreds.map((row) => {
                      const margin = (row.predicted_gross_profit / (row.predicted_revenue || 1)) * 100.0;
                      return (
                        <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                          <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)] flex items-center gap-1.5">
                            <Clock size={12} className="text-[var(--text-muted)]" />
                            {new Date(row.target_date).toLocaleDateString(undefined, { month: 'long', year: 'numeric' })}
                          </td>
                          <td className="py-3.5 px-4 text-right text-[var(--text-primary)] font-mono font-semibold">${row.predicted_revenue.toLocaleString()}</td>
                          <td className="py-3.5 px-4 text-right text-[var(--state-error)] font-mono">${row.predicted_expenses.toLocaleString()}</td>
                          <td className="py-3.5 px-4 text-right text-[var(--state-success)] font-mono font-bold">${row.predicted_gross_profit.toLocaleString()}</td>
                          <td className="py-3.5 px-4 text-right text-[var(--primary-purple)] font-mono font-semibold">{margin.toFixed(1)}%</td>
                          <td className="py-3.5 px-4 text-right text-[var(--state-info)] font-mono font-bold">${row.predicted_cash_flow.toLocaleString()}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {engineTab === 'warehouse' && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {warehousePreds.map((row) => (
                  <div key={row.id} className="p-4 border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl">
                    <span className="text-[11px] text-[var(--primary-purple)] font-bold block mb-1 font-mono">
                      Timeline: {new Date(row.target_date).toLocaleDateString()}
                    </span>
                    <h4 className="font-bold text-[var(--text-primary)] text-sm">Space Projection</h4>
                    
                    <div className="mt-4 space-y-2 text-xs">
                      <div className="flex justify-between">
                        <span className="text-[var(--text-secondary)]">Rack Utilization:</span>
                        <span className="text-[var(--text-primary)] font-mono font-bold">{row.predicted_rack_utilization_pct}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[var(--text-secondary)]">Overall Capacity:</span>
                        <span className="text-[var(--text-primary)] font-mono font-bold">{row.predicted_warehouse_capacity_pct}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-[var(--text-secondary)]">Worker Load Index:</span>
                        <span className="text-[var(--state-info)] font-mono font-bold">x{row.predicted_worker_load}</span>
                      </div>
                    </div>

                    <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] text-xs text-[var(--text-secondary)]">
                      {row.predicted_future_storage_needs}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab D: What-If Scenario Simulator */}
      {activeTab === 'whatif' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="glass-card p-6 space-y-4">
            <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] pb-3">
              <Sliders className="text-[var(--primary-purple)]" size={18} />
              <h3 className="font-bold text-sm text-[var(--text-primary)]">Custom Scenario Shocks</h3>
            </div>

            <form onSubmit={handleSimulate} className="space-y-4 text-xs">
              <div>
                <label className="text-[var(--text-secondary)] block mb-1 font-bold uppercase text-[10px]">Scenario Title</label>
                <input
                  type="text"
                  value={scenarioName}
                  onChange={(e) => setScenarioName(e.target.value)}
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                  required
                />
              </div>

              <div>
                <div className="flex justify-between mb-1">
                  <label className="text-[var(--text-secondary)] font-semibold">Supplier Shipment Delays</label>
                  <span className="text-[var(--primary-purple)] font-mono font-bold">+{supplierDelay} days</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="14"
                  value={supplierDelay}
                  onChange={(e) => setSupplierDelay(parseInt(e.target.value))}
                  className="w-full accent-[var(--primary-purple)] cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between mb-1">
                  <label className="text-[var(--text-secondary)] font-semibold">Consumer Demand Bump</label>
                  <span className="text-[var(--primary-purple)] font-mono font-bold">+{demandIncrease}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={demandIncrease}
                  onChange={(e) => setDemandIncrease(parseInt(e.target.value))}
                  className="w-full accent-[var(--primary-purple)] cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between mb-1">
                  <label className="text-[var(--text-secondary)] font-semibold">Temperature Surge</label>
                  <span className="text-[var(--state-error)] font-mono font-bold flex items-center gap-0.5">
                    <Thermometer size={12} /> +{tempIncrease}°C
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="15"
                  value={tempIncrease}
                  onChange={(e) => setTempIncrease(parseInt(e.target.value))}
                  className="w-full accent-rose-500 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between mb-1">
                  <label className="text-[var(--text-secondary)] font-semibold">Physical Rack Capacity Reduction</label>
                  <span className="text-[var(--state-warning)] font-mono font-bold">-{capacityReduction}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="50"
                  value={capacityReduction}
                  onChange={(e) => setCapacityReduction(parseInt(e.target.value))}
                  className="w-full accent-amber-500 cursor-pointer"
                />
              </div>

              <div className="flex items-center gap-2 py-2">
                <input
                  type="checkbox"
                  id="promo"
                  checked={promoCancelled}
                  onChange={(e) => setPromoCancelled(e.target.checked)}
                  className="w-4 h-4 rounded accent-[var(--primary-purple)] cursor-pointer"
                />
                <label htmlFor="promo" className="text-[var(--text-secondary)] font-semibold cursor-pointer">
                  Cancel Active Campaigns (Loss in demand velocity)
                </label>
              </div>

              <button
                type="submit"
                disabled={simulating}
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white font-bold rounded-xl flex items-center justify-center gap-1.5 cursor-pointer shadow-sm"
              >
                <Play size={14} />
                {simulating ? 'Simulating Shocks...' : 'Calculate Proactive Impact'}
              </button>
            </form>
          </div>

          <div className="glass-card p-6 lg:col-span-2 space-y-6">
            <div className="border-b border-[var(--border-subtle)] pb-3 flex justify-between items-center">
              <h3 className="font-bold text-sm text-[var(--text-primary)]">Impact Analysis & Recommendations</h3>
              {simResult && <span className="text-xs text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2.5 py-0.5 rounded-full font-bold">{simResult.scenario_name}</span>}
            </div>

            {!simResult ? (
              <div className="flex flex-col justify-center items-center py-12 text-[var(--text-muted)] text-xs text-center">
                <Sliders size={32} className="mb-3 opacity-50" />
                Select shock factors on the left and trigger simulation to preview supply chain impacts.
              </div>
            ) : (
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className={`p-4 rounded-xl border ${simResult.predicted_revenue_impact >= 0 ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)]' : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]'}`}>
                    <span className="text-xs font-bold text-[var(--text-secondary)] block">Est Revenue Impact</span>
                    <h4 className={`text-2xl font-black font-mono mt-1 ${simResult.predicted_revenue_impact >= 0 ? 'text-[var(--state-success)]' : 'text-[var(--state-error)]'}`}>
                      {simResult.predicted_revenue_impact >= 0 ? '+' : ''}${simResult.predicted_revenue_impact.toLocaleString()}
                    </h4>
                  </div>
                  <div className={`p-4 rounded-xl border ${simResult.predicted_cash_flow_impact >= 0 ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)]' : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]'}`}>
                    <span className="text-xs font-bold text-[var(--text-secondary)] block">Est Cash Flow Impact</span>
                    <h4 className={`text-2xl font-black font-mono mt-1 ${simResult.predicted_cash_flow_impact >= 0 ? 'text-[var(--state-success)]' : 'text-[var(--state-error)]'}`}>
                      {simResult.predicted_cash_flow_impact >= 0 ? '+' : ''}${simResult.predicted_cash_flow_impact.toLocaleString()}
                    </h4>
                  </div>
                </div>

                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-[var(--text-secondary)] uppercase tracking-wider">Estimated Stockout Risks</h4>
                  {simResult.predicted_stockout_risk_products.length === 0 ? (
                    <div className="text-xs text-[var(--state-success)] flex items-center gap-1.5 font-medium">
                      <CheckCircle size={14} /> Supply chain remains fully covered under this shock level.
                    </div>
                  ) : (
                    <div className="max-h-[180px] overflow-y-auto border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl p-3 space-y-2">
                      {simResult.predicted_stockout_risk_products.map((p: any) => (
                        <div key={p.product_id} className="flex justify-between items-center text-xs border-b border-[var(--border-subtle)] pb-2 last:border-b-0 last:pb-0">
                          <div>
                            <span className="text-[var(--text-primary)] font-bold">{p.product_name}</span>
                            <span className="text-[11px] font-mono text-[var(--text-muted)] block">{p.sku} | Stock: {p.current_stock} units</span>
                          </div>
                          <div className="text-right">
                            <span className="text-[var(--state-error)] font-bold block">Deficit: {p.projected_deficit} units</span>
                            <span className="text-[10px] text-[var(--text-muted)] block">Stockout in {p.days_to_stockout} days</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-[var(--text-secondary)] uppercase tracking-wider">AI Proactive Recommendations</h4>
                  <div className="p-4 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl text-xs text-[var(--text-primary)] space-y-2">
                    {simResult.recommendations.split(' | ').map((rec: string, i: number) => (
                      <div key={i} className="flex gap-2">
                        <span className="text-[var(--primary-purple)] font-extrabold">•</span>
                        <span>{rec}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {historicalScenarios.length > 0 && (
              <div className="border-t border-[var(--border-subtle)] pt-4 space-y-3">
                <h4 className="text-xs font-bold text-[var(--text-secondary)] uppercase tracking-wider">Simulation Run Logs</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-[180px] overflow-y-auto pr-1">
                  {historicalScenarios.map((scen) => (
                    <div key={scen.id} className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex flex-col justify-between hover:border-[var(--primary-purple)]/40">
                      <div>
                        <div className="flex justify-between text-[11px]">
                          <span className="font-bold text-[var(--text-primary)] truncate max-w-[140px]">{scen.scenario_name}</span>
                          <span className="text-[var(--text-muted)] font-mono">{new Date(scen.created_at).toLocaleDateString()}</span>
                        </div>
                        <p className="text-[11px] text-[var(--text-secondary)] mt-2 line-clamp-2">{scen.recommendations}</p>
                      </div>
                      <div className="mt-3 flex justify-between text-[11px] font-bold">
                        <span className={scen.predicted_revenue_impact >= 0 ? 'text-[var(--state-success)] font-mono' : 'text-[var(--state-error)] font-mono'}>
                          Rev: ${scen.predicted_revenue_impact.toLocaleString()}
                        </span>
                        <button
                          onClick={() => setSimResult(scen)}
                          className="text-[var(--primary-purple)] hover:underline cursor-pointer"
                        >
                          Load Details
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 5. Prediction Feedback Dialog/Form Overlay */}
      {feedbackTarget && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fade-in">
          <div className="glass-card p-6 border border-[var(--border-app)] bg-[var(--bg-modal)] rounded-2xl max-w-md w-full space-y-4 shadow-2xl">
            <h3 className="font-bold text-[var(--text-primary)] text-base">Prediction Quality Feedback</h3>
            <p className="text-xs text-[var(--text-secondary)]">
              Submit real-world operational results to refine NeuroStackX&apos;s forecast confidence index.
            </p>

            <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl text-xs">
              <div className="font-bold text-[var(--text-primary)]">Prediction #{feedbackTarget.id}</div>
              <div className="mt-1 flex justify-between text-[var(--text-secondary)]">
                <span>Type: {feedbackTarget.prediction_type}</span>
                <span>Forecast: <strong className="font-mono text-[var(--text-primary)]">{feedbackTarget.predicted_value}</strong></span>
              </div>
            </div>

            {feedbackSuccess ? (
              <div className="py-6 text-center text-xs text-[var(--state-success)] font-semibold space-y-2">
                <CheckCircle className="mx-auto text-[var(--state-success)]" size={24} />
                <span>Feedback submitted successfully. Thank you!</span>
              </div>
            ) : (
              <form onSubmit={handleFeedbackSubmit} className="space-y-4 text-xs">
                <div className="space-y-2">
                  <label className="text-[var(--text-secondary)] block font-bold uppercase text-[10px]">Prediction Accuracy Status</label>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setIsAccurate(true)}
                      className={`flex-1 py-2 rounded-xl border flex items-center justify-center gap-1.5 font-bold cursor-pointer transition-all ${
                        isAccurate 
                          ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]' 
                          : 'bg-transparent text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                      }`}
                    >
                      <ThumbsUp size={14} /> Accurate
                    </button>
                    <button
                      type="button"
                      onClick={() => setIsAccurate(false)}
                      className={`flex-1 py-2 rounded-xl border flex items-center justify-center gap-1.5 font-bold cursor-pointer transition-all ${
                        !isAccurate 
                          ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]' 
                          : 'bg-transparent text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                      }`}
                    >
                      <ThumbsDown size={14} /> Inaccurate
                    </button>
                  </div>
                </div>

                <div>
                  <label className="text-[var(--text-secondary)] block mb-1 font-bold uppercase text-[10px]">Actual Operations Value</label>
                  <input
                    type="number"
                    step="0.01"
                    value={actualValue}
                    onChange={(e) => setActualValue(parseFloat(e.target.value) || 0)}
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                    required
                  />
                </div>

                <div>
                  <label className="text-[var(--text-secondary)] block mb-1 font-bold uppercase text-[10px]">User Observations / Comments</label>
                  <textarea
                    value={userComments}
                    onChange={(e) => setUserComments(e.target.value)}
                    placeholder="e.g. Demand spike due to holiday weekend; supplier shipment delayed by customs."
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] outline-none focus:border-[var(--border-focus)] h-20 resize-none"
                  />
                </div>

                <div className="flex gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setFeedbackTarget(null)}
                    className="flex-1 py-2.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] text-[var(--text-secondary)] font-semibold border border-[var(--border-app)] rounded-xl cursor-pointer"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="flex-1 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white font-bold rounded-xl cursor-pointer shadow-sm"
                  >
                    Submit Result
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
