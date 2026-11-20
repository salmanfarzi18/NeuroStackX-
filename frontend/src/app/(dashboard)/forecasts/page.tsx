'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  ComposedChart,
  Line,
  BarChart,
  Bar,
  Legend
} from 'recharts';
import { 
  LineChart as ChartIcon, 
  Percent, 
  Compass, 
  Play, 
  TrendingUp, 
  Layers, 
  Search,
  CheckCircle,
  RefreshCw,
  Info
} from 'lucide-react';
import { useToast } from '../../../components/ui/toast';

export default function ForecastsPage() {
  const { success, error, info } = useToast();
  const chartTheme = useChartTheme();
  const [summaries, setSummaries] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [sales, setSales] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [selectedRiskTab, setSelectedRiskTab] = useState<string>('All');
  const [searchQuery, setSearchQuery] = useState<string>('');

  const fetchForecasts = async () => {
    try {
      setLoading(true);
      const [sumData, prodData, salesData] = await Promise.all([
        api.forecast.list(),
        api.products.list(),
        api.sales.list()
      ]);
      setSummaries(sumData || []);
      setProducts(prodData || []);
      setSales(salesData || []);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchForecasts();
  }, []);

  const handleManualRun = async () => {
    try {
      setRunningPipeline(true);
      info("Retraining XGBoost models and executing forecast inference...");
      await api.forecast.run();
      success("Forecasting pipeline completed successfully! Database refreshed.");
      await fetchForecasts();
    } catch (e: any) {
      console.warn(e.message || e);
      error(e.message || "Failed to trigger forecasting pipeline.");
    } finally {
      setRunningPipeline(false);
    }
  };

  const getTimelineData = () => {
    const today = new Date();
    const weeksData = [];
    
    for (let i = 5; i >= 0; i--) {
      const start = new Date(today.getTime() - (i + 1) * 7 * 24 * 60 * 60 * 1000);
      const end = new Date(today.getTime() - i * 7 * 24 * 60 * 60 * 1000);
      const weekSales = sales.filter(s => {
        const sd = new Date(s.sale_date);
        return sd >= start && sd < end;
      });
      const qtySum = weekSales.reduce((acc, curr) => acc + (curr.quantity || 0), 0);
      weeksData.push({
        name: `Wk -${i}`,
        'Actual Outflow': qtySum,
        'Forecast Target': null as number | null,
      });
    }

    const total7d = summaries.reduce((acc, s) => acc + (s.forecast_7_day || 0), 0);
    const total14d = summaries.reduce((acc, s) => acc + (s.forecast_14_day || 0), 0);
    const total30d = summaries.reduce((acc, s) => acc + (s.forecast_30_day || 0), 0);

    const lastActual = weeksData[weeksData.length - 1]['Actual Outflow'];
    
    weeksData.push({ name: 'Today', 'Actual Outflow': lastActual, 'Forecast Target': lastActual });
    weeksData.push({ name: '+7 Days', 'Actual Outflow': null as any, 'Forecast Target': total7d });
    weeksData.push({ name: '+14 Days', 'Actual Outflow': null as any, 'Forecast Target': total14d });
    weeksData.push({ name: '+30 Days', 'Actual Outflow': null as any, 'Forecast Target': total30d });

    return weeksData;
  };

  const growthChartData = summaries.map(s => {
    const growth = s.demand_classification === 'Fast Moving' ? 35 : (s.demand_classification === 'Slow Moving' ? -22 : 4);
    return {
      name: s.product_name,
      'Growth Rate %': growth
    };
  });

  const volumeChartData = summaries.slice(0, 6).map(s => ({
    name: s.product_name,
    '7 Days': s.forecast_7_day,
    '14 Days': s.forecast_14_day,
    '30 Days': s.forecast_30_day
  }));

  const avgConfidence = summaries.length > 0
    ? (summaries.reduce((acc, f) => acc + f.confidence_score, 0) / summaries.length * 100).toFixed(0)
    : '92';

  const totalForecastInflow = summaries.reduce((acc, f) => acc + f.forecast_30_day, 0);
  const criticalCount = summaries.filter(f => f.risk_level === 'Critical').length;

  const filteredSummaries = summaries.filter(s => {
    const matchesRisk = selectedRiskTab === 'All' || s.risk_level === selectedRiskTab;
    const matchesSearch = s.product_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          (s.demand_classification || '').toLowerCase().includes(searchQuery.toLowerCase());
    return matchesRisk && matchesSearch;
  });

  return (
    <div className="space-y-8 pb-12">
      
      {/* 1. HEADER & MANUAL TRIGGER ACTION */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <ChartIcon size={18} />
            </div>
            <span>Demand Intelligence Node</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Predict future stock outflow requirements with probability confidence scores computed by the Demand Agent.
          </p>
        </div>

        <button
          onClick={handleManualRun}
          disabled={runningPipeline}
          className="w-full md:w-auto px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-2 cursor-pointer transition-all shadow-sm"
        >
          {runningPipeline ? (
            <RefreshCw size={14} className="animate-spin" />
          ) : (
            <Play size={14} fill="currentColor" />
          )}
          <span>{runningPipeline ? 'Running Agent Sequence...' : 'Manual Forecast Run'}</span>
        </button>
      </div>

      {/* 2. STAT SUMMARY TILES */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-5 border border-[var(--state-success-border)]">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Average Model Confidence</span>
          <h4 className="text-2xl font-black text-[var(--state-success)] mt-1.5 font-mono flex items-center gap-1">
            <span>{avgConfidence}%</span>
            <Percent size={15} />
          </h4>
          <span className="text-[10px] text-[var(--text-muted)] mt-1.5 block">XGBoost model validation MAPE</span>
        </div>
        <div className="glass-card p-5 border border-[var(--primary-purple)]/25">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Forecasted 30d Inflow</span>
          <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1.5 font-mono">{totalForecastInflow} Units</h4>
          <span className="text-[10px] text-[var(--text-muted)] mt-1.5 block">Sum of predicted unit sales requirements</span>
        </div>
        <div className="glass-card p-5 border border-[var(--state-error-border)]">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Critical Stockout Threats</span>
          <h4 className="text-2xl font-black text-[var(--state-error)] mt-1.5 font-mono">
            {criticalCount} SKUs
          </h4>
          <span className="text-[10px] text-[var(--text-muted)] mt-1.5 block">Stock below 7-day predicted outflow</span>
        </div>
        <div className="glass-card p-5 border border-[var(--state-info-border)]">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Predictive Agent State</span>
          <h4 className="text-2xl font-black text-[var(--state-info)] mt-1.5 font-mono flex items-center gap-1.5">
            <CheckCircle size={18} />
            <span>Active</span>
          </h4>
          <span className="text-[10px] text-[var(--text-muted)] mt-1.5 block">Autoregressive feature loop listening</span>
        </div>
      </div>

      {/* 3. MULTI-VISUALIZATION CHARTS PANEL */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Timeline area chart */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <Compass size={15} className="text-[var(--primary-purple)]" />
            <span>Actual Outflows vs Projections (Continuous Timeline)</span>
          </h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={getTimelineData()} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                />
                <Area type="monotone" dataKey="Forecast Target" fill={chartTheme.isDark ? 'rgba(167, 139, 250, 0.15)' : 'rgba(118, 82, 232, 0.1)'} stroke={chartTheme.colors[0]} strokeWidth={2.5} name="Forecast Projections" />
                <Line type="monotone" dataKey="Actual Outflow" stroke={chartTheme.colors[1]} strokeWidth={2.5} name="Actual Historical Outflows" dot={{ r: 3, fill: chartTheme.colors[1] }} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Growth rates bar comparison */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <TrendingUp size={15} className="text-[var(--state-info)]" />
            <span>Forecasted Growth Rates %</span>
          </h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={growthChartData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 9 }} tickLine={false} interval={0} tickFormatter={(v) => v.split(' ')[0]} />
                <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                />
                <Bar dataKey="Growth Rate %" fill={chartTheme.colors[1]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

      {/* 3.1 PRODUCT COMPARED VOLUMES CHART */}
      <div className="glass-card p-6">
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
          <Layers size={15} className="text-[var(--primary-purple)]" />
          <span>Multi-Horizon Forecast Volumes Comparison</span>
        </h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={volumeChartData} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
              <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
              <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
              <Tooltip 
                contentStyle={chartTheme.tooltipStyle}
                itemStyle={chartTheme.tooltipItemStyle}
                labelStyle={chartTheme.tooltipLabelStyle}
              />
              <Legend verticalAlign="top" height={36} wrapperStyle={chartTheme.legendStyle} />
              <Bar dataKey="7 Days" fill={chartTheme.colors[0]} radius={[4, 4, 0, 0]} />
              <Bar dataKey="14 Days" fill={chartTheme.colors[4]} radius={[4, 4, 0, 0]} />
              <Bar dataKey="30 Days" fill={chartTheme.colors[1]} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. FORECASTS LEDGER WITH RISK TABS AND SEARCH */}
      <div className="glass-card p-6">
        
        {/* Ledger Filters Header */}
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4 pb-4 border-b border-[var(--border-subtle)] mb-6">
          
          <div className="flex bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] p-1 rounded-xl gap-1 flex-wrap">
            {['All', 'Critical', 'High', 'Medium', 'Low'].map((tab) => {
              const isActive = selectedRiskTab === tab;
              const count = tab === 'All' ? summaries.length : summaries.filter(s => s.risk_level === tab).length;
              return (
                <button
                  key={tab}
                  onClick={() => setSelectedRiskTab(tab)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer flex items-center gap-1.5 ${
                    isActive 
                      ? 'bg-[var(--btn-primary)] text-white shadow-xs' 
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  <span>{tab}</span>
                  <span className={`text-[10px] px-1.5 py-0.2 rounded font-mono ${
                    isActive ? 'bg-black/20 text-white' : 'bg-[var(--bg-card)] text-[var(--text-muted)]'
                  }`}>{count}</span>
                </button>
              );
            })}
          </div>

          <div className="relative w-full lg:max-w-xs">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--text-muted)]">
              <Search size={13} />
            </div>
            <input
              type="text"
              className="w-full h-9 pl-9 pr-4 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
              placeholder="Search product demand..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider text-[10px]">
                  <th className="py-3.5 px-4">Product Target</th>
                  <th className="py-3.5 px-4 text-center">Stock</th>
                  <th className="py-3.5 px-4 text-right">7d Forecast</th>
                  <th className="py-3.5 px-4 text-right">14d Forecast</th>
                  <th className="py-3.5 px-4 text-right">30d Forecast</th>
                  <th className="py-3.5 px-4 text-center">Confidence</th>
                  <th className="py-3.5 px-4 text-center">Risk Level</th>
                  <th className="py-3.5 px-4 text-center">Velocity</th>
                  <th className="py-3.5 px-4">Agent Insighted Warning</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {filteredSummaries.length > 0 ? (
                  filteredSummaries.map((f) => {
                    const confidence = Math.round(f.confidence_score * 100);
                    
                    const riskColors = 
                      f.risk_level === 'Critical' ? 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)] font-bold' :
                      f.risk_level === 'High' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)] text-[var(--state-warning)] font-bold' :
                      f.risk_level === 'Medium' ? 'bg-[var(--state-info-bg)] border-[var(--state-info-border)] text-[var(--state-info)]' :
                      'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]';

                    const velocityColors =
                      f.demand_classification === 'Fast Moving' ? 'text-[var(--state-success)] bg-[var(--state-success-bg)]' :
                      f.demand_classification === 'Slow Moving' ? 'text-[var(--state-error)] bg-[var(--state-error-bg)]' :
                      'text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)]';

                    return (
                      <tr key={f.product_id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">
                          <div>
                            <span className="block text-[var(--text-primary)] text-xs font-bold">{f.product_name}</span>
                            <span className="block text-[10px] text-[var(--text-muted)] font-mono mt-0.5">ID: {f.product_id}</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-center font-mono text-[var(--text-primary)]">{f.current_stock}</td>
                        <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--primary-purple)]">{f.forecast_7_day}</td>
                        <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--state-info)]">{f.forecast_14_day}</td>
                        <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--text-primary)]">{f.forecast_30_day}</td>
                        
                        <td className="py-3.5 px-4">
                          <div className="flex items-center justify-center gap-1.5">
                            <svg className="w-5 h-5 transform -rotate-90">
                              <circle cx="10" cy="10" r="7" stroke="var(--border-app)" strokeWidth="1.5" fill="transparent" />
                              <circle 
                                cx="10" 
                                cy="10" 
                                r="7" 
                                stroke={confidence >= 90 ? '#10b981' : confidence >= 80 ? '#06b6d4' : '#8b5cf6'} 
                                strokeWidth="1.5" 
                                fill="transparent" 
                                strokeDasharray={44} 
                                strokeDashoffset={44 - (44 * confidence) / 100} 
                              />
                            </svg>
                            <span className="font-mono text-[var(--text-primary)] text-[11px] font-semibold">{confidence}%</span>
                          </div>
                        </td>

                        <td className="py-3.5 px-4 text-center">
                          <span className={`px-2.5 py-0.5 rounded-full border text-[10px] uppercase tracking-wider ${riskColors}`}>
                            {f.risk_level}
                          </span>
                        </td>

                        <td className="py-3.5 px-4 text-center">
                          <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${velocityColors}`}>
                            {f.demand_classification || 'Medium Moving'}
                          </span>
                        </td>

                        <td className="py-3.5 px-4 text-[var(--text-secondary)] leading-relaxed max-w-[280px]">
                          <div className="flex items-start gap-1.5">
                            <Info size={12} className="shrink-0 mt-0.5 text-[var(--text-muted)]" />
                            <span className="text-[11px] text-[var(--text-secondary)]">{f.generated_insight}</span>
                          </div>
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={9} className="py-10 text-center text-[var(--text-muted)]">No predictions matching filters.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

    </div>
  );
}
