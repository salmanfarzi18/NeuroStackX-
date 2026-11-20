"use client";

import React, { useState, useEffect } from 'react';
import { 
  Rocket, 
  TrendingUp, 
  AlertTriangle, 
  ShieldCheck, 
  Zap, 
  Play,
  ArrowUpRight,
  TrendingDown,
  Activity,
  Package,
  Layers
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip as RechartsTooltip, 
  ResponsiveContainer,
  LineChart,
  Line
} from 'recharts';
import { api } from '../../../lib/api';
import { useChartTheme } from '../../../components/ui/chart-theme';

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
    'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)]'
  } ${className}`}>
    {children}
  </div>
);

export default function FastMovingCenter() {
  const chartTheme = useChartTheme();
  const [stats, setStats] = useState<any>(null);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [stockouts, setStockouts] = useState<any[]>([]);
  const [explosive, setExplosive] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningAnalysis, setRunningAnalysis] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsData, riskData, growthData, explosiveData] = await Promise.all([
        api.agents.fastMoving.getStatistics().catch(() => null),
        api.agents.fastMoving.getStockoutRisk().catch(() => []),
        api.agents.fastMoving.getHighGrowth().catch(() => []),
        api.agents.fastMoving.getExplosiveDemand().catch(() => [])
      ]);
      
      setStats(statsData);
      setAssessments(growthData || []);
      setStockouts(riskData || []);
      setExplosive(explosiveData || []);
    } catch (error) {
      console.warn("Error fetching fast moving data:", error);
    }
    setLoading(false);
  };

  const handleRunAnalysis = async () => {
    setRunningAnalysis(true);
    try {
      await api.agents.fastMoving.runAnalysis();
      await fetchData();
    } catch (error) {
      console.warn("Error running analysis:", error);
    }
    setRunningAnalysis(false);
  };

  if (loading && !stats) {
    return (
      <div className="flex h-[60vh] items-center justify-center">
        <div className="text-center space-y-4">
          <Activity className="h-10 w-10 text-[var(--primary-purple)] animate-spin mx-auto" />
          <div className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] animate-pulse">
            LOADING DEMAND INTELLIGENCE...
          </div>
        </div>
      </div>
    );
  }

  // Prepare chart data
  const chartData = assessments.slice(0, 10).map(a => ({
    name: a.product_name.length > 12 ? a.product_name.substring(0, 10) + '...' : a.product_name,
    fullName: a.product_name,
    growth: a.growth_percentage,
    velocity: a.sales_velocity
  }));

  const stockoutChart = stockouts.slice(0, 10).map(s => ({
    name: `ID: ${s.product_id}`,
    productName: s.product_name || `Product ${s.product_id}`,
    days: s.days_remaining
  }));

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      
      {/* Header Panel */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
            <Rocket size={22} className="text-[var(--state-warning)]" />
            Fast Moving Intelligence Center
          </h2>
          <div className="text-xs text-[var(--text-secondary)] mt-1 flex items-center gap-2">
            Dynamic Demand Detection & Stock-Out Prevention Engine
            <Badge variant="warning">AGENT FLEET</Badge>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button 
            onClick={handleRunAnalysis} 
            disabled={runningAnalysis}
            className={runningAnalysis ? 'animate-pulse' : ''}
          >
            <Play size={14} className={runningAnalysis ? 'animate-spin' : ''} />
            {runningAnalysis ? 'ANALYZING MARKET...' : 'RUN DEMAND ANALYSIS'}
          </Button>
        </div>
      </div>

      {/* Top Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-warning)]">
              <TrendingUp size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">FAST MOVING PRODUCTS</span>
            <span className="text-3xl font-black text-[var(--text-primary)] mt-2 font-mono">
              {stats?.fast_moving_products || 0}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-warning)] text-[10px] font-bold tracking-wider uppercase">
              <ArrowUpRight size={12} className="mr-1" />
              Active monitoring
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-error)]">
              <Zap size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">EXPLOSIVE DEMAND</span>
            <span className="text-3xl font-black text-[var(--state-error)] mt-2 font-mono">
              {stats?.critical_products || 0}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-error)] text-[10px] font-bold tracking-wider uppercase">
              <AlertTriangle size={12} className="mr-1" />
              Action required
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-error)]">
              <AlertTriangle size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">PREDICTED STOCK-OUTS</span>
            <span className="text-3xl font-black text-[var(--state-error)] mt-2 font-mono">
              {stats?.predicted_stockouts || 0}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-error)] text-[10px] font-bold tracking-wider uppercase">
              <TrendingDown size={12} className="mr-1" />
              Emergency risk
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col p-6 relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity text-[var(--state-success)]">
              <ShieldCheck size={64} />
            </div>
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest">REVENUE PROTECTED</span>
            <span className="text-3xl font-black text-[var(--state-success)] mt-2 font-mono">
              ₹{stats?.estimated_revenue_protected?.toFixed(2) || '0.00'}
            </span>
            <div className="mt-4 flex items-center text-[var(--state-success)] text-[10px] font-bold tracking-wider uppercase">
              <ShieldCheck size={12} className="mr-1" />
              Safety stock optimized
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Analytics Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Growth Chart */}
        <Card>
          <CardHeader>
            <CardTitle>
              <TrendingUp size={14} className="text-[var(--state-warning)]" /> TOP GROWTH PRODUCTS (%)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} vertical={false} />
                  <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                  <RechartsTooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    formatter={(value: any, name: any, props: any) => [`+${value}%`, 'Growth']}
                    labelFormatter={(label, items) => {
                      const item = chartData.find(d => d.name === label);
                      return item ? item.fullName : label;
                    }}
                  />
                  <Bar dataKey="growth" fill={chartTheme.colors[3]} radius={[4, 4, 0, 0]} name="Growth %" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Stockout Timeline */}
        <Card>
          <CardHeader>
            <CardTitle>
              <AlertTriangle size={14} className="text-[var(--state-error)]" /> PREDICTED STOCK-OUT TIMELINE (DAYS)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stockoutChart} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} vertical={false} />
                  <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                  <RechartsTooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    formatter={(value: any) => [`${value} Days`, 'Remaining']}
                    labelFormatter={(label) => {
                      const item = stockoutChart.find(d => d.name === label);
                      return item ? item.productName : label;
                    }}
                  />
                  <Line type="monotone" dataKey="days" stroke={chartTheme.colors[4]} strokeWidth={2.5} dot={{ r: 4, fill: chartTheme.colors[4] }} activeDot={{ r: 6 }} name="Days Remaining" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Explosive Demand Board */}
      {explosive.length > 0 && (
        <Card className="border-[var(--state-error-border)]">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-[var(--state-error)]">
              <Zap size={14} className="text-[var(--state-warning)]" /> EXPLOSIVE DEMAND BOARD
            </CardTitle>
            <Badge variant="destructive" className="animate-pulse">CRITICAL ACTION REQUIRED</Badge>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)] text-[10px] uppercase tracking-widest text-[var(--text-secondary)]">
                    <th className="p-4 font-bold">Product</th>
                    <th className="p-4 font-bold text-center">Growth</th>
                    <th className="p-4 font-bold text-center">Sales Velocity</th>
                    <th className="p-4 font-bold text-center">Recommended Safety Stock</th>
                    <th className="p-4 font-bold text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="text-xs divide-y divide-[var(--border-subtle)]">
                  {explosive.map((e, idx) => (
                    <tr key={idx} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="p-4 font-bold text-[var(--text-primary)]">{e.product_name}</td>
                      <td className="p-4 text-center text-[var(--state-error)] font-extrabold font-mono">+{e.growth_percentage}%</td>
                      <td className="p-4 text-center text-[var(--state-warning)] font-mono font-semibold">{e.sales_velocity.toFixed(1)} / day</td>
                      <td className="p-4 text-center text-[var(--state-warning)] font-mono font-semibold">{e.recommended_safety_stock} units</td>
                      <td className="p-4 text-right">
                        <Badge variant="destructive" className="animate-pulse">EMERGENCY</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {/* All Assessments */}
      <Card>
        <CardHeader>
          <CardTitle>
            <Layers size={14} className="text-[var(--state-info)]" /> DEMAND INTELLIGENCE ASSESSMENTS
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)] text-[10px] uppercase tracking-widest text-[var(--text-secondary)]">
                  <th className="p-4 font-bold">Product Name</th>
                  <th className="p-4 font-bold text-center">Growth</th>
                  <th className="p-4 font-bold text-center">Velocity</th>
                  <th className="p-4 font-bold text-center">Velocity Score</th>
                  <th className="p-4 font-bold text-center">Days to Stockout</th>
                  <th className="p-4 font-bold text-center">Loss Risk</th>
                  <th className="p-4 font-bold text-right">Procurement</th>
                </tr>
              </thead>
              <tbody className="text-xs divide-y divide-[var(--border-subtle)]">
                {assessments.map((a, idx) => (
                  <tr key={idx} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="p-4 font-bold text-[var(--text-primary)]">{a.product_name}</td>
                    <td className="p-4 text-center text-[var(--state-warning)] font-bold font-mono">+{a.growth_percentage}%</td>
                    <td className="p-4 text-center font-mono text-[var(--text-secondary)]">{a.sales_velocity.toFixed(1)}/day</td>
                    <td className="p-4">
                      <div className="flex items-center justify-center gap-2">
                        <div className="w-16 h-1.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-subtle)] rounded-full overflow-hidden">
                          <div 
                            className={`h-full ${
                              a.fast_moving_score > 80 ? 'bg-[var(--state-error)]' : 
                              a.fast_moving_score > 50 ? 'bg-[var(--state-warning)]' : 'bg-[var(--state-info)]'
                            }`} 
                            style={{ width: `${a.fast_moving_score}%` }}
                          ></div>
                        </div>
                        <span className="text-[10px] font-mono font-bold text-[var(--text-secondary)]">{a.fast_moving_score}</span>
                      </div>
                    </td>
                    <td className="p-4 text-center font-mono font-semibold">
                      {a.days_until_stockout === null ? (
                        <span className="text-[var(--text-muted)]">—</span>
                      ) : (
                        <span className={a.days_until_stockout < 5 ? 'text-[var(--state-error)] font-extrabold' : 'text-[var(--state-warning)]'}>
                          {a.days_until_stockout} Days
                        </span>
                      )}
                    </td>
                    <td className="p-4 text-center text-[var(--state-success)] font-bold font-mono">
                      ₹{a.estimated_lost_revenue.toFixed(2)}
                    </td>
                    <td className="p-4 text-right">
                      <Badge 
                        variant={
                          a.recommended_procurement_priority === 'EMERGENCY' ? 'destructive' :
                          a.recommended_procurement_priority === 'PRIORITY' ? 'warning' : 'outline'
                        }
                      >
                        {a.recommended_procurement_priority}
                      </Badge>
                    </td>
                  </tr>
                ))}
                {assessments.length === 0 && (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-[var(--text-muted)]">
                      No active fast moving assessments found. Run analysis.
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
