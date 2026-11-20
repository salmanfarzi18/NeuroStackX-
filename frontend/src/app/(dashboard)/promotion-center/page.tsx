"use client";

import React, { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer,
  LineChart, Line, PieChart, Pie, Cell
} from 'recharts';
import { 
  Sparkles, 
  Megaphone, 
  AlertTriangle, 
  TrendingUp, 
  DollarSign, 
  Layers, 
  Play, 
  CheckCircle,
  HelpCircle,
  Activity
} from 'lucide-react';

const Card = ({ children, className = '' }: any) => (
  <div className={`bg-[var(--bg-card)] border border-[var(--border-app)] rounded-xl overflow-hidden shadow-xs transition-all duration-300 hover:border-[var(--primary-purple)]/40 ${className}`}>
    {children}
  </div>
);

const CardHeader = ({ children, className = '' }: any) => (
  <div className={`p-4 flex flex-col space-y-1 border-b border-[var(--border-subtle)] bg-[var(--bg-table-header)] ${className}`}>
    {children}
  </div>
);

const CardTitle = ({ children, className = '' }: any) => (
  <h3 className={`text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5 ${className}`}>
    {children}
  </h3>
);

const CardContent = ({ children, className = '' }: any) => (
  <div className={`p-4 ${className}`}>
    {children}
  </div>
);

const Button = ({ children, className = '', onClick, disabled = false, variant = 'default' }: any) => (
  <button 
    onClick={onClick} 
    disabled={disabled}
    className={`inline-flex items-center justify-center rounded-lg text-xs font-bold transition-all h-9 px-4 py-2 cursor-pointer gap-1.5 disabled:opacity-50 ${
      variant === 'destructive' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] hover:opacity-90' : 
      variant === 'outline' ? 'bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)]' :
      'bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white shadow-xs'
    } ${className}`}
  >
    {children}
  </button>
);

const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <div className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[10px] font-bold tracking-wider uppercase ${
    variant === 'outline' ? 'border-[var(--border-app)] text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)]' : 
    variant === 'success' ? 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]' :
    variant === 'destructive' ? 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]' :
    variant === 'warning' ? 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]' :
    'border-[var(--primary-purple-subtle)] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]'
  } ${className}`}>
    {children}
  </div>
);

export default function PromotionCenter() {
  const chartTheme = useChartTheme();
  const [campaigns, setCampaigns] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [statistics, setStatistics] = useState<any>(null);
  const [highPriority, setHighPriority] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningAgent, setRunningAgent] = useState(false);

  const fetchPromotionData = async () => {
    setLoading(true);
    try {
      const [campaignRes, recRes, statRes, hpRes] = await Promise.all([
        api.agents.promotion.campaigns().catch(() => []),
        api.agents.promotion.recommendations().catch(() => []),
        api.agents.promotion.statistics().catch(() => null),
        api.agents.promotion.highPriority().catch(() => []),
      ]);

      setCampaigns(campaignRes || []);
      setRecommendations(recRes || []);
      setStatistics(statRes || null);
      setHighPriority(hpRes || []);
    } catch (error) {
      console.warn("Error fetching promotion data", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPromotionData();
  }, []);

  const runPromotionAgent = async () => {
    setRunningAgent(true);
    try {
      await api.agents.promotion.run();
      await fetchPromotionData();
    } catch (error) {
      console.warn("Failed to run agent", error);
    } finally {
      setRunningAgent(false);
    }
  };

  const COLORS = chartTheme.colors;

  const campaignDistribution = campaigns.reduce((acc: any, c: any) => {
    const existing = acc.find((item: any) => item.name === c.campaign_type);
    if (existing) {
      existing.value += 1;
    } else {
      acc.push({ name: c.campaign_type, value: 1 });
    }
    return acc;
  }, []);

  if (loading && !statistics) {
    return (
      <div className="flex h-[60vh] items-center justify-center">
        <div className="text-center space-y-4">
          <Activity className="h-10 w-10 text-[var(--primary-purple)] animate-spin mx-auto" />
          <div className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] animate-pulse">
            LOADING PROMOTION INTELLIGENCE...
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      
      {/* Header Panel */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
            <Sparkles size={22} className="text-[var(--primary-purple)]" />
            Promotion Intelligence Engine
          </h2>
          <div className="text-xs text-[var(--text-secondary)] mt-1 flex items-center gap-2">
            Automated Revenue Recovery & Waste Reduction System
            <Badge>AGENT FLEET</Badge>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button 
            onClick={runPromotionAgent} 
            disabled={runningAgent}
            className={runningAgent ? 'animate-pulse' : ''}
          >
            <Play size={14} className={runningAgent ? 'animate-spin' : ''} />
            {runningAgent ? 'GENERATING PROMOTIONS...' : 'RUN PROMOTION AGENT'}
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--primary-purple)]">
              <Megaphone size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">ACTIVE CAMPAIGNS</span>
            <span className="text-3xl font-black text-[var(--text-primary)] mt-2 font-mono">
              {statistics?.active_campaigns || campaigns.length}
            </span>
            <div className="mt-4 flex items-center text-[var(--primary-purple)] text-[10px] font-bold tracking-wider uppercase">
              <TrendingUp size={12} className="mr-1" />
              Campaign Distribution Live
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-error)]">
              <AlertTriangle size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">HIGH PRIORITY PROMOTIONS</span>
            <span className="text-3xl font-black text-[var(--state-error)] mt-2 font-mono font-bold">
              {highPriority.length}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-error)] text-[10px] font-bold tracking-wider uppercase">
              <AlertTriangle size={12} className="mr-1" />
              Critical Risk Areas
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-success)]">
              <DollarSign size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">ESTIMATED RECOVERY</span>
            <span className="text-3xl font-black text-[var(--state-success)] mt-2 font-mono">
              ₹{statistics?.estimated_recovery?.toFixed(2) || campaigns.reduce((sum, c) => sum + c.estimated_revenue_recovery, 0).toFixed(2)}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-success)] text-[10px] font-bold tracking-wider uppercase">
              <CheckCircle size={12} className="mr-1" />
              Targeted Revenue
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-info)]">
              <Layers size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">LOSS PREVENTED</span>
            <span className="text-3xl font-black text-[var(--state-info)] mt-2 font-mono">
              ₹{statistics?.estimated_loss_prevented?.toFixed(2) || recommendations.reduce((sum, r) => sum + r.expected_loss_prevented, 0).toFixed(2)}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-info)] text-[10px] font-bold tracking-wider uppercase">
              <TrendingUp size={12} className="mr-1" />
              Wasted Inventory Saved
            </div>
          </CardContent>
        </Card>
      </div>

      {/* High Priority Board & Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* High Priority Board */}
        <Card className="lg:col-span-1 border-[var(--state-error-border)]">
          <CardHeader>
            <CardTitle className="text-[var(--state-error)] flex items-center gap-1.5">
              <AlertTriangle size={14} className="text-[var(--state-error)] animate-pulse" /> HIGH PRIORITY BOARD
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 max-h-[300px] overflow-y-auto pr-1">
            {highPriority.length === 0 ? (
              <div className="text-xs text-[var(--text-muted)] text-center py-12">No high priority promotions needed.</div>
            ) : (
              highPriority.map((hp) => (
                <div key={hp.id} className="p-3 bg-[var(--bg-surface-elevated)] rounded-lg border border-[var(--state-error-border)] transition-all">
                  <div className="flex justify-between items-start mb-2">
                    <h4 className="font-bold text-[var(--text-primary)] text-xs uppercase tracking-wide truncate max-w-[120px]">{hp.campaign_name}</h4>
                    <span className="px-1.5 py-0.5 text-[9px] font-extrabold rounded bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]">
                      {hp.priority_level}
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-[10px] text-[var(--text-secondary)]">
                    <span>Type: <strong className="text-[var(--text-primary)] font-mono">{hp.campaign_type}</strong></span>
                    <span className="text-[var(--state-success)] font-bold font-mono">₹{hp.estimated_revenue_recovery.toFixed(2)}</span>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Campaign Distribution Chart */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>CAMPAIGN DISTRIBUTION</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[268px] flex items-center justify-center">
              {campaignDistribution.length === 0 ? (
                <div className="text-xs text-[var(--text-muted)] text-center py-12">No campaign distribution data.</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={campaignDistribution}
                      cx="50%"
                      cy="48%"
                      innerRadius={60}
                      outerRadius={90}
                      fill={chartTheme.colors[0]}
                      paddingAngle={4}
                      dataKey="value"
                      stroke={chartTheme.pieCellStroke}
                      label={({ name, percent }) => `${name} ${((percent || 0) * 100).toFixed(0)}%`}
                      labelLine={{ stroke: chartTheme.axisStroke, strokeWidth: 1 }}
                    >
                      {campaignDistribution.map((entry: any, index: number) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip 
                      contentStyle={chartTheme.tooltipStyle}
                      itemStyle={chartTheme.tooltipItemStyle}
                      labelStyle={chartTheme.tooltipLabelStyle}
                    />
                    <Legend verticalAlign="bottom" height={36} iconType="circle" iconSize={8} wrapperStyle={chartTheme.legendStyle} />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Promotion Table */}
      <Card>
        <CardHeader>
          <CardTitle>
            <Megaphone size={14} className="text-[var(--primary-purple)]" /> ACTIVE PROMOTIONS & RECOMMENDATIONS
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)] text-[10px] uppercase tracking-widest text-[var(--text-secondary)]">
                  <th className="p-4 font-bold">Product ID</th>
                  <th className="p-4 font-bold">Campaign / Rec Type</th>
                  <th className="p-4 font-bold">Risk Source</th>
                  <th className="p-4 font-bold text-center">Confidence Score</th>
                  <th className="p-4 font-bold text-center">Expected Recovery</th>
                  <th className="p-4 font-bold text-center">Priority</th>
                  <th className="p-4 font-bold text-right">Status</th>
                </tr>
              </thead>
              <tbody className="text-xs divide-y divide-[var(--border-subtle)]">
                {recommendations.slice(0, 15).map((rec) => (
                  <tr key={`rec-${rec.id}`} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="p-4 font-bold text-[var(--text-primary)] font-mono">#{rec.product_id}</td>
                    <td className="p-4">
                      <span className="px-2 py-0.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] rounded border border-[var(--border-app)] text-[10px] font-bold uppercase tracking-wide">
                        {rec.recommended_campaign}
                      </span>
                    </td>
                    <td className="p-4 text-[var(--text-secondary)] font-medium uppercase tracking-wide text-[10px]">{rec.risk_source}</td>
                    <td className="p-4 text-center font-mono font-bold text-[var(--text-secondary)]">{(rec.confidence_score * 100).toFixed(1)}%</td>
                    <td className="p-4 text-center text-[var(--state-success)] font-bold font-mono">₹{rec.expected_revenue.toFixed(2)}</td>
                    <td className="p-4 text-center">
                      <Badge 
                        variant={
                          rec.risk_level === 'EMERGENCY' ? 'destructive' :
                          rec.risk_level === 'CRITICAL' || rec.risk_level === 'HIGH' ? 'warning' : 'outline'
                        }
                      >
                        {rec.risk_level}
                      </Badge>
                    </td>
                    <td className="p-4 text-right">
                      <Badge variant="outline">{rec.status}</Badge>
                    </td>
                  </tr>
                ))}
                {recommendations.length === 0 && (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-[var(--text-muted)]">
                      No active recommendations or campaigns found. Run the promotion agent to generate them.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
