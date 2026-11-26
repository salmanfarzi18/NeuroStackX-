"use client";

import React, { useState, useEffect } from 'react';
import { api } from '@/lib/api';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  DollarSign, TrendingUp, TrendingDown, Activity, ShieldAlert,
  AlertTriangle, CheckCircle, Leaf, Package, Brain
} from 'lucide-react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer
} from 'recharts';

export default function BusinessIntelligencePage() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);
  const chartTheme = useChartTheme();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const res = await api.business.getDashboard();
      setData(res);
    } catch (err) {
      console.warn(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-[500px]">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
        <p className="mt-4 text-[var(--text-secondary)] text-xs font-semibold uppercase tracking-wider">
          Aggregating enterprise intelligence & preparing executive summary...
        </p>
      </div>
    );
  }

  if (!data || data.error) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-[500px] text-[var(--state-error)]">
        <AlertTriangle className="h-12 w-12 mb-4" />
        <h2 className="text-xl font-bold">Failed to load Business Intelligence Data</h2>
        <p className="text-xs text-[var(--text-secondary)] mt-1">{data?.error || "Unknown error occurred"}</p>
      </div>
    );
  }

  const {
    enterprise_readiness_score,
    financial_summary,
    kpi_summary,
    alert_counts,
    green_warehouse_score,
    sustainability_grade
  } = data;

  const mockChartData = [
    { month: 'Jan', revenue: financial_summary.revenue * 0.7, profit: financial_summary.net_profit * 0.6 },
    { month: 'Feb', revenue: financial_summary.revenue * 0.8, profit: financial_summary.net_profit * 0.7 },
    { month: 'Mar', revenue: financial_summary.revenue * 0.85, profit: financial_summary.net_profit * 0.75 },
    { month: 'Apr', revenue: financial_summary.revenue * 0.9, profit: financial_summary.net_profit * 0.8 },
    { month: 'May', revenue: financial_summary.revenue * 0.95, profit: financial_summary.net_profit * 0.9 },
    { month: 'Jun', revenue: financial_summary.revenue, profit: financial_summary.net_profit },
  ];

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[var(--text-primary)] flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Brain size={18} />
            </div>
            <span>Enterprise Business Intelligence</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Phase 18 Executive Decision Platform</p>
        </div>
        <div className="flex gap-4 items-center">
          <div className="text-right">
            <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--text-secondary)]">Enterprise Readiness</div>
            <div className="text-2xl font-black text-[var(--primary-purple)] font-mono">
              {enterprise_readiness_score}<span className="text-xs text-[var(--text-muted)] font-normal">/100</span>
            </div>
          </div>
        </div>
      </div>

      {/* Financial KPIs row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="flex justify-between items-start relative z-10">
            <div>
              <p className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">Revenue</p>
              <h3 className="text-2xl font-black mt-2 text-[var(--text-primary)] font-mono">
                ${(financial_summary.revenue || 0).toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2})}
              </h3>
            </div>
            <div className="p-2.5 bg-[var(--state-success-bg)] border border-[var(--state-success-border)] rounded-xl">
              <DollarSign className="h-5 w-5 text-[var(--state-success)]" />
            </div>
          </div>
          <div className="mt-4 flex items-center text-xs relative z-10">
            {financial_summary.revenue_growth_pct >= 0 ? (
              <span className="flex items-center text-[var(--state-success)] font-bold">
                <TrendingUp className="h-3.5 w-3.5 mr-1" />
                +{financial_summary.revenue_growth_pct}%
              </span>
            ) : (
              <span className="flex items-center text-[var(--state-error)] font-bold">
                <TrendingDown className="h-3.5 w-3.5 mr-1" />
                {financial_summary.revenue_growth_pct}%
              </span>
            )}
            <span className="text-[var(--text-muted)] ml-2">vs last period</span>
          </div>
        </div>

        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="flex justify-between items-start relative z-10">
            <div>
              <p className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">Net Profit</p>
              <h3 className="text-2xl font-black mt-2 text-[var(--text-primary)] font-mono">
                ${(financial_summary.net_profit || 0).toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2})}
              </h3>
            </div>
            <div className="p-2.5 bg-[var(--state-info-bg)] border border-[var(--state-info-border)] rounded-xl">
              <Activity className="h-5 w-5 text-[var(--state-info)]" />
            </div>
          </div>
          <div className="mt-4 flex items-center text-xs relative z-10">
            <span className="font-semibold text-[var(--text-secondary)]">{financial_summary.gross_margin_pct?.toFixed(1)}% Gross Margin</span>
          </div>
        </div>

        <div className="glass-card p-6 relative overflow-hidden group">
          <div className="flex justify-between items-start relative z-10">
            <div>
              <p className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider">Inventory Value</p>
              <h3 className="text-2xl font-black mt-2 text-[var(--text-primary)] font-mono">
                ${(financial_summary.inventory_value || 0).toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2})}
              </h3>
            </div>
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl">
              <Package className="h-5 w-5 text-[var(--primary-purple)]" />
            </div>
          </div>
          <div className="mt-4 flex items-center text-xs text-[var(--text-muted)] relative z-10">
            Across all warehouses
          </div>
        </div>

        <div className="glass-card p-6 border-[var(--state-success-border)] bg-[var(--state-success-bg)]/40 relative overflow-hidden group">
          <div className="flex justify-between items-start relative z-10">
            <div>
              <p className="text-[11px] font-bold text-[var(--state-success)] uppercase tracking-wider">Sustainability</p>
              <h3 className="text-2xl font-black mt-2 text-[var(--state-success)] font-mono">
                {green_warehouse_score}<span className="text-sm font-normal opacity-75">/100</span>
              </h3>
            </div>
            <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-success-border)] rounded-xl">
              <Leaf className="h-5 w-5 text-[var(--state-success)]" />
            </div>
          </div>
          <div className="mt-4 flex items-center text-xs relative z-10">
            <span className="bg-[var(--bg-card)] text-[var(--state-success)] font-bold px-2.5 py-0.5 rounded-full border border-[var(--state-success-border)]">
              Grade {sustainability_grade}
            </span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Charts */}
        <div className="lg:col-span-2 glass-card p-6 flex flex-col">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp className="h-5 w-5 text-[var(--primary-purple)]" />
            <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">Financial Trajectory</h3>
          </div>
          <div className="flex-1 min-h-[290px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={mockChartData} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={chartTheme.colors[0]} stopOpacity={0.3}/>
                    <stop offset="95%" stopColor={chartTheme.colors[0]} stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="colorProfit" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.gridStroke} />
                <XAxis dataKey="month" axisLine={false} tickLine={false} stroke={chartTheme.axisStroke} tick={{fill: chartTheme.tickFill, fontSize: 11}} />
                <YAxis axisLine={false} tickLine={false} stroke={chartTheme.axisStroke} tick={{fill: chartTheme.tickFill, fontSize: 11}} tickFormatter={(value) => `₹${value/1000}k`} />
                <RechartsTooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                  formatter={(value: any) => [`₹${(value || 0).toLocaleString()}`, '']}
                />
                <Area type="monotone" dataKey="revenue" name="Revenue" stroke={chartTheme.colors[0]} strokeWidth={2.5} fillOpacity={1} fill="url(#colorRevenue)" />
                <Area type="monotone" dataKey="profit" name="Net Profit" stroke="#10b981" strokeWidth={2.5} fillOpacity={1} fill="url(#colorProfit)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Actionable Alerts */}
        <div className="glass-card p-6 flex flex-col max-h-[400px]">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2 text-[var(--text-primary)] font-bold text-sm uppercase tracking-wider">
              <ShieldAlert className="h-5 w-5 text-[var(--state-error)]" />
              <span>Active Alerts</span>
            </div>
            <span className="bg-[var(--state-error-bg)] text-[var(--state-error)] text-[11px] font-bold px-2.5 py-0.5 rounded-full border border-[var(--state-error-border)]">
              {alert_counts.emergency + alert_counts.critical} Critical
            </span>
          </div>
          <div className="flex-1 overflow-y-auto pr-1 space-y-3">
            {alert_counts.emergency > 0 && (
              <div className="p-3.5 bg-[var(--state-error-bg)] rounded-xl border border-[var(--state-error-border)] flex items-start gap-3">
                <AlertTriangle className="h-4 w-4 text-[var(--state-error)] shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-[var(--state-error)]">Emergency Actions Required</h4>
                  <p className="text-[11px] text-[var(--text-primary)] mt-1">{alert_counts.emergency} emergency alerts demand immediate executive attention.</p>
                </div>
              </div>
            )}
            {alert_counts.critical > 0 && (
              <div className="p-3.5 bg-[var(--state-warning-bg)] rounded-xl border border-[var(--state-warning-border)] flex items-start gap-3">
                <ShieldAlert className="h-4 w-4 text-[var(--state-warning)] shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-[var(--state-warning)]">Critical Warnings</h4>
                  <p className="text-[11px] text-[var(--text-primary)] mt-1">{alert_counts.critical} critical business alerts flagged by AI.</p>
                </div>
              </div>
            )}
            {alert_counts.warning > 0 && (
              <div className="p-3.5 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)] flex items-start gap-3">
                <AlertTriangle className="h-4 w-4 text-[var(--state-warning)] shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-[var(--text-primary)]">Advisory Warnings</h4>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-1">{alert_counts.warning} advisory warnings on supply chain.</p>
                </div>
              </div>
            )}
            {alert_counts.emergency === 0 && alert_counts.critical === 0 && (
              <div className="p-6 text-center flex flex-col items-center justify-center">
                <CheckCircle className="h-8 w-8 text-[var(--state-success)] mb-2 opacity-60" />
                <h4 className="text-xs font-bold text-[var(--text-primary)]">System Healthy</h4>
                <p className="text-[11px] text-[var(--text-secondary)] mt-1">No critical business alerts active.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* KPI Section */}
      <div>
        <h2 className="text-sm font-bold uppercase tracking-wider mb-4 text-[var(--text-primary)]">Enterprise KPI Matrix</h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
          {Object.entries(kpi_summary).slice(0, 10).map(([key, value]: any) => (
            <div key={key} className="glass-card p-4 hover:border-[var(--primary-purple)] transition-colors cursor-pointer group">
              <h4 className="text-[10px] font-bold text-[var(--text-secondary)] uppercase truncate" title={key}>{key}</h4>
              <div className="mt-1.5 text-xl font-black text-[var(--text-primary)] font-mono group-hover:text-[var(--primary-purple)] transition-colors">
                {typeof value === 'number' ? 
                  (value > 1000 ? (value/1000).toFixed(1) + 'k' : value % 1 === 0 ? value : value.toFixed(1)) 
                  : value}
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
