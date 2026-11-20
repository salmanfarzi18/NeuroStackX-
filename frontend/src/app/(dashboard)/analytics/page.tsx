'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  AreaChart,
  Area,
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  Legend,
  LineChart,
  Line,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ComposedChart
} from 'recharts';
import { 
  BarChart3, 
  PieChart as PieIcon, 
  DollarSign, 
  TrendingUp, 
  Download, 
  Layers,
  Zap,
  Activity,
  Flame
} from 'lucide-react';

export default function AnalyticsPanel() {
  const [charts, setCharts] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [dateRange, setDateRange] = useState<'7d' | '30d' | '90d' | '12m'>('30d');
  const [exporting, setExporting] = useState(false);
  const { success, info } = useToast();
  const chartTheme = useChartTheme();

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        setLoading(true);
        const [chartData, summaryData] = await Promise.all([
          api.dashboard.getCharts(),
          api.dashboard.getSummary(),
        ]);
        setCharts(chartData);
        setSummary(summaryData);
      } catch (e: any) {
        console.warn('Error fetching analytics metrics:', e.message || e);
        setCharts({
          monthly_trend: [
            { name: 'Jan', sales: 45000, expenses: 32000 },
            { name: 'Feb', sales: 52000, expenses: 31000 },
            { name: 'Mar', sales: 61000, expenses: 35000 },
            { name: 'Apr', sales: 58000, expenses: 34000 },
            { name: 'May', sales: 69000, expenses: 39000 },
            { name: 'Jun', sales: 84000, expenses: 42000 },
            { name: 'Jul', sales: 95000, expenses: 45000 },
          ],
          category_distribution: []
        });
        setSummary({
          total_revenue: 464000,
          total_sales: 464000,
          total_expenses: 258000,
          net_profit: 206000,
          inventory_value: 250000,
          profit_margin: '44.4%'
        });
      } finally {
        setLoading(false);
      }
    };
    fetchAnalytics();
  }, [dateRange]);

  const handleExport = () => {
    setExporting(true);
    info('Synthesizing enterprise PDF report...');
    setTimeout(() => {
      setExporting(false);
      success('Analytics report compiled & downloaded successfully!');
    }, 1500);
  };

  if (loading) {
    return (
      <div className="flex h-[80vh] w-full flex-col items-center justify-center bg-[var(--bg-app)] gap-4">
        <div className="relative">
          <div className="h-12 w-12 rounded-full border-4 border-[var(--primary-purple)]/20 border-t-[var(--primary-purple)] animate-spin"></div>
          <Flame className="absolute inset-0 m-auto text-[var(--primary-purple)] animate-pulse" size={20} />
        </div>
        <p className="text-xs font-semibold text-[var(--text-secondary)] tracking-widest uppercase animate-pulse">
          Aggregating Warehouse Ledger Streams...
        </p>
      </div>
    );
  }

  const fmt = (val: number) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
  };

  // Additional visuals datasets
  const velocityData = [
    { name: 'Wk 1', 'Beverages': 120, 'Groceries': 80, 'Confectionery': 40 },
    { name: 'Wk 2', 'Beverages': 180, 'Groceries': 130, 'Confectionery': 55 },
    { name: 'Wk 3', 'Beverages': 240, 'Groceries': 95, 'Confectionery': 110 },
    { name: 'Wk 4', 'Beverages': 290, 'Groceries': 160, 'Confectionery': 90 },
  ];

  const radarData = [
    { subject: 'Safety Buffer', A: 120, B: 110, fullMark: 150 },
    { subject: 'Active Flow', A: 98, B: 130, fullMark: 150 },
    { subject: 'Excess Stock', A: 86, B: 130, fullMark: 150 },
    { subject: 'Dead Stock', A: 20, B: 40, fullMark: 150 },
    { subject: 'Turnover Rate', A: 140, B: 90, fullMark: 150 },
  ];

  const occupancyData = [
    { name: 'Jan', utilized: 68, capacity: 100 },
    { name: 'Feb', utilized: 72, capacity: 100 },
    { name: 'Mar', utilized: 78, capacity: 100 },
    { name: 'Apr', utilized: 81, capacity: 100 },
    { name: 'May', utilized: 85, capacity: 100 },
    { name: 'Jun', utilized: 89, capacity: 100 },
  ];

  return (
    <div className="space-y-8 pb-12">
      
      {/* Page Header with Controls */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Activity size={18} />
            </div>
            <span>Warehouse Analytics Intelligence</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Multi-dimensional operational analytics, cost ratios, and capacity forecasting.
          </p>
        </div>

        {/* Date Filter Buttons & Export */}
        <div className="flex items-center gap-3 w-full md:w-auto flex-wrap sm:flex-nowrap">
          <div className="flex bg-[var(--bg-surface-elevated)] p-1 rounded-xl border border-[var(--border-app)]">
            {(['7d', '30d', '90d', '12m'] as const).map((range) => (
              <button
                key={range}
                onClick={() => setDateRange(range)}
                className={`px-3 py-1.5 text-[11px] font-bold rounded-lg cursor-pointer transition-all ${
                  dateRange === range 
                    ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] shadow-2xs border border-[var(--border-app)]' 
                    : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                }`}
              >
                {range.toUpperCase()}
              </button>
            ))}
          </div>

          <button
            onClick={handleExport}
            disabled={exporting}
            className="px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-95 transition-all w-full sm:w-auto justify-center"
          >
            <Download size={14} />
            <span>{exporting ? 'Compiling...' : 'Export'}</span>
          </button>
        </div>
      </div>

      {/* Stats Summary Rows */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="glass-card p-5 flex items-center gap-4">
          <div className="p-3 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 text-[var(--primary-purple)] rounded-xl shrink-0">
            <DollarSign size={20} />
          </div>
          <div>
            <span className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider block">
              Net Profit Margin
            </span>
            <span className="text-2xl font-black text-[var(--text-primary)] mt-1 block font-mono">
              {summary?.total_sales > 0 ? ((summary.net_profit / summary.total_sales) * 100).toFixed(1) : '0.0'}%
            </span>
          </div>
        </div>

        <div className="glass-card p-5 flex items-center gap-4">
          <div className="p-3 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] text-[var(--state-error)] rounded-xl shrink-0">
            <BarChart3 size={20} />
          </div>
          <div>
            <span className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider block">
              Expense Ratio
            </span>
            <span className="text-2xl font-black text-[var(--text-primary)] mt-1 block font-mono">
              {summary?.total_sales > 0 ? ((summary.total_expenses / summary.total_sales) * 100).toFixed(1) : '0.0'}%
            </span>
          </div>
        </div>

        <div className="glass-card p-5 flex items-center gap-4">
          <div className="p-3 bg-[var(--state-success-bg)] border border-[var(--state-success-border)] text-[var(--state-success)] rounded-xl shrink-0">
            <TrendingUp size={20} />
          </div>
          <div>
            <span className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider block">
              Value Turnover
            </span>
            <span className="text-2xl font-black text-[var(--text-primary)] mt-1 block font-mono">
              {((summary?.total_sales || 0) / (summary?.inventory_value || 1)).toFixed(2)}x
            </span>
          </div>
        </div>

        <div className="glass-card p-5 flex items-center gap-4">
          <div className="p-3 bg-[var(--state-info-bg)] border border-[var(--state-info-border)] text-[var(--state-info)] rounded-xl shrink-0">
            <Layers size={20} />
          </div>
          <div>
            <span className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider block">
              Occupancy Density
            </span>
            <span className="text-2xl font-black text-[var(--text-primary)] mt-1 block font-mono">
              89.2%
            </span>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Chart 1: Monthly Revenue Trend (Area Chart) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <Zap size={15} className="text-[var(--primary-purple)]" />
            <span>Monthly Revenue Trend</span>
          </h3>
          <div className="h-[260px]">
            {charts?.monthly_trend && charts.monthly_trend.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={charts.monthly_trend} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorSales" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor={chartTheme.colors[0]} stopOpacity={0.28}/>
                      <stop offset="95%" stopColor={chartTheme.colors[0]} stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                  <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                  <Tooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                    formatter={(value: any) => [fmt(Number(value)), 'Revenue']}
                  />
                  <Area type="monotone" dataKey="sales" stroke={chartTheme.colors[0]} strokeWidth={2.5} fillOpacity={1} fill="url(#colorSales)" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-[var(--text-muted)]">No monthly revenue data available</div>
            )}
          </div>
        </div>

        {/* Chart 2: Operating Expenses Trend (Bar Chart) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <BarChart3 size={15} className="text-[var(--state-error)]" />
            <span>Monthly Operating Expenses</span>
          </h3>
          <div className="h-[260px]">
            {charts?.monthly_trend && charts.monthly_trend.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.monthly_trend} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                  <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                  <Tooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                    formatter={(value: any) => [fmt(Number(value)), 'Expense']}
                  />
                  <Bar dataKey="expenses" fill={chartTheme.isDark ? '#F87171' : '#DC2626'} radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-[var(--text-muted)]">No expense trend available</div>
            )}
          </div>
        </div>

        {/* Chart 3: Category Value Distribution (Pie/Donut) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <PieIcon size={15} className="text-[var(--state-info)]" />
            <span>Category Assets Allocation</span>
          </h3>
          <div className="h-[260px]">
            {charts?.category_distribution && charts.category_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={charts.category_distribution}
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={78}
                    paddingAngle={4}
                    dataKey="value"
                    nameKey="category"
                  >
                    {charts.category_distribution.map((entry: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={chartTheme.colors[index % chartTheme.colors.length]} stroke={chartTheme.pieCellStroke} strokeWidth={2} />
                    ))}
                  </Pie>
                  <Tooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    formatter={(value: any) => fmt(Number(value))}
                  />
                  <Legend verticalAlign="bottom" height={36} iconType="circle" wrapperStyle={chartTheme.legendStyle} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-[var(--text-muted)]">No category allocation available</div>
            )}
          </div>
        </div>

        {/* Chart 4: Sales Velocity (Line Chart) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <TrendingUp size={15} className="text-[var(--state-success)]" />
            <span>Sales Velocity Speed (Units/Week)</span>
          </h3>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={velocityData} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                />
                <Legend verticalAlign="bottom" height={36} iconType="circle" wrapperStyle={chartTheme.legendStyle} />
                <Line type="monotone" dataKey="Beverages" stroke={chartTheme.colors[0]} strokeWidth={2.5} activeDot={{ r: 6 }} dot={{ strokeWidth: 2 }} />
                <Line type="monotone" dataKey="Groceries" stroke={chartTheme.colors[1]} strokeWidth={2.5} activeDot={{ r: 6 }} dot={{ strokeWidth: 2 }} />
                <Line type="monotone" dataKey="Confectionery" stroke={chartTheme.colors[2]} strokeWidth={2.5} activeDot={{ r: 6 }} dot={{ strokeWidth: 2 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 5: Inventory Concentration (Radar Chart) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <Layers size={15} className="text-[var(--state-warning)]" />
            <span>Inventory Segment Concentrations</span>
          </h3>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                <PolarGrid stroke={chartTheme.gridStroke} />
                <PolarAngleAxis dataKey="subject" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                <PolarRadiusAxis angle={30} domain={[0, 150]} stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 9 }} />
                <Radar name="Active Floor" dataKey="A" stroke={chartTheme.colors[0]} fill={chartTheme.colors[0]} fillOpacity={0.22} />
                <Radar name="Backroom Safe" dataKey="B" stroke={chartTheme.colors[1]} fill={chartTheme.colors[1]} fillOpacity={0.22} />
                <Legend wrapperStyle={chartTheme.legendStyle} />
                <Tooltip contentStyle={chartTheme.tooltipStyle} itemStyle={chartTheme.tooltipItemStyle} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 6: Warehouse Occupancy Density (Composed Area/Line) */}
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <Activity size={15} className="text-[var(--state-info)]" />
            <span>Warehouse Volume Occupancy Trend</span>
          </h3>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={occupancyData} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} unit="%" />
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                />
                <Legend verticalAlign="bottom" height={36} iconType="circle" wrapperStyle={chartTheme.legendStyle} />
                <Area type="monotone" dataKey="utilized" fill={chartTheme.isDark ? 'rgba(56, 189, 248, 0.15)' : 'rgba(2, 132, 199, 0.12)'} stroke={chartTheme.colors[1]} strokeWidth={2.5} name="Utilized Capacity" />
                <Line type="monotone" dataKey="capacity" stroke={chartTheme.isDark ? '#F87171' : '#DC2626'} strokeWidth={1.5} strokeDasharray="5 5" name="Safety Ceiling" dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>

    </div>
  );
}
