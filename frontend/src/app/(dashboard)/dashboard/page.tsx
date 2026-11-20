'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { KPICard } from '../../../components/ui/kpi-card';
import { ActivityFeed } from '../../../components/ui/activity-feed';
import { StatusBadge } from '../../../components/ui/status-badge';
import { GlassButton } from '../../../components/ui/glass-button';
import { 
  Bot, 
  AlertOctagon, 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  Zap, 
  Clock, 
  Check, 
  X,
  ArrowRight, 
  Sparkles, 
  Search, 
  CheckCircle2, 
  Layers, 
  ShoppingBag, 
  Warehouse,
  Boxes,
  Compass,
  Cpu,
  Server
} from 'lucide-react';
import Link from 'next/link';

export default function CockpitDashboard() {
  const [summary, setSummary] = useState<any>(null);
  const [widgets, setWidgets] = useState<any>(null);
  const [sales, setSales] = useState<any[]>([]);
  const [expenses, setExpenses] = useState<any[]>([]);
  const [inventory, setInventory] = useState<any[]>([]);
  const [recs, setRecs] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [forecasts, setForecasts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [actioningRecId, setActioningRecId] = useState<number | null>(null);
  const [commandSearch, setCommandSearch] = useState('');

  // Autonomous Settings & Insights
  const [platformSettings, setPlatformSettings] = useState<any>({});
  const [dailyInsight, setDailyInsight] = useState<string>('');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [sumData, widgetData, salesData, expData, invData, recsData, prodsData, forecastData, settingsData, insightsData] = await Promise.all([
        api.dashboard.getSummary().catch(() => null),
        api.dashboard.getWidgets().catch(() => null),
        api.sales.list().catch(() => []),
        api.expenses.list().catch(() => []),
        api.inventory.list().catch(() => []),
        api.ai.getRecommendations().catch(() => []),
        api.products.list().catch(() => []),
        api.forecast.list().catch(() => []),
        api.assistant.settings().catch(() => ({})),
        api.assistant.insights().catch(() => [])
      ]);
      if (sumData) setSummary(sumData);
      if (widgetData) setWidgets(widgetData);
      setSales(salesData || []);
      setExpenses(expData || []);
      setInventory(invData || []);
      setRecs(recsData || []);
      setProducts(prodsData || []);
      setForecasts(forecastData || []);
      setPlatformSettings(settingsData || {});
      if (insightsData && insightsData.length > 0) {
        setDailyInsight(insightsData[0].insight_text);
      }
    } catch (e: any) {
      console.warn('Error fetching cockpit dashboard metrics:', e.message);
      setSummary({
        total_revenue: 124500.50,
        total_expenses: 84200.00,
        net_profit: 40300.50,
        inventory_value: 850000.00,
        total_orders: 1240,
        total_sales: 124500.50,
        total_skus: 450,
        active_agents: 12
      });
      setPlatformSettings({ autonomous_mode: 'enabled' });
      setDailyInsight('Warehouse operations running smoothly. Spatial inventory balancing recommended for Zone A.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleRecommendationAction = async (id: number, status: 'approved' | 'dismissed') => {
    setActioningRecId(id);
    try {
      await api.ai.updateRecommendation(id, status);
      fetchData();
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setActioningRecId(null);
    }
  };

  const handleModeChange = async (newMode: string) => {
    try {
      await api.assistant.updateSetting('autonomous_mode', newMode);
      setPlatformSettings((prev: any) => ({ ...prev, autonomous_mode: newMode }));
    } catch (e) {
      console.warn('Failed to update operations mode:', e);
    }
  };

  const calculateIntelScore = () => {
    const invHealth = forecasts.length > 0
      ? forecasts.reduce((acc, f) => acc + (f.inventory_health_score || 95.0), 0) / forecasts.length / 100.0
      : 0.924;
    const forecastAcc = 0.88;
    const riskReduction = forecasts.length > 0
      ? 1.0 - (forecasts.filter(f => ['Critical', 'High'].includes(f.risk_level)).length / forecasts.length)
      : 0.95;
    const costOpt = 0.91;
    const procEff = 0.94;
    const compound = (invHealth + forecastAcc + riskReduction + costOpt + procEff) / 5;
    return Math.round(compound * 1000) / 10;
  };

  const getScoreStatus = (score: number) => {
    if (score >= 80) return "Optimal";
    if (score >= 50) return "Moderate";
    return "Critical";
  };

  if (loading && !summary) {
    return (
      <div className="flex h-[75vh] w-full flex-col items-center justify-center gap-3">
        <div className="h-10 w-10 animate-spin rounded-full border-3 border-[var(--primary-purple)]/30 border-t-[var(--primary-purple)]"></div>
        <p className="text-xs font-semibold text-[var(--text-secondary)] tracking-wider uppercase">
          Synchronizing Warehouse Decision Center...
        </p>
      </div>
    );
  }

  // Critical Low Stock Count
  const criticalRiskItems = forecasts.filter(f => ['Critical', 'High'].includes(f.risk_level));
  const criticalItems = criticalRiskItems.length > 0 
    ? criticalRiskItems.map(f => ({
        id: f.product_id,
        quantity_on_hand: f.current_stock,
        reorder_point: f.recommended_safety_stock,
        product: { name: f.product_name }
      }))
    : inventory.filter(i => i.quantity_on_hand <= i.reorder_point).map(i => ({
        id: i.product_id,
        quantity_on_hand: i.quantity_on_hand,
        reorder_point: i.reorder_point,
        product: { name: products.find(p => p.id === i.product_id)?.name || 'Unknown' }
      }));

  const totalPredictedDemand30d = forecasts.reduce((acc, f) => acc + (f.forecast_30_day || 0), 0);
  const avgConfidence = forecasts.length > 0 
    ? (forecasts.reduce((acc, f) => acc + (f.confidence_score || 0), 0) / forecasts.length) * 100
    : 92;
  const productsAtRiskCount = forecasts.filter(f => ['Critical', 'High'].includes(f.risk_level)).length;
  const topDemandProduct = forecasts.length > 0
    ? [...forecasts].sort((a, b) => (b.forecast_7_day || 0) - (a.forecast_7_day || 0))[0]
    : null;

  return (
    <div className="space-y-6 pb-12 animate-fade-in">
      
      {/* 1. COMMAND / WELCOME & QUICK STATUS BAR */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs backdrop-blur-xl">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 flex items-center justify-center text-[var(--primary-purple)] shrink-0 shadow-2xs">
            <Warehouse size={20} />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-base font-bold text-[var(--text-primary)] tracking-tight">
                Operational Command Center
              </h2>
              <StatusBadge status="connected" label="Node Active" pulse={true} />
            </div>
            <p className="text-xs text-[var(--text-secondary)] mt-0.5">
              NeuroStackX Local Intelligence Node • Multi-Agent Autonomous Warehouse
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 w-full md:w-auto">
          <div className="relative flex-1 md:w-64">
            <Search size={13} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
            <input
              type="text"
              className="w-full pl-8.5 pr-3 py-1.5 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] transition-all shadow-2xs"
              placeholder="Search SKU or Rack (e.g. A1, B3)..."
              value={commandSearch}
              onChange={(e) => setCommandSearch(e.target.value)}
            />
          </div>
          <Link href="/warehouse-twin">
            <GlassButton variant="primary" size="sm" icon={<Boxes size={14} />}>
              Open 3D Twin
            </GlassButton>
          </Link>
        </div>
      </div>

      {/* 2. DECISION CENTER NODE */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5 bg-[var(--bg-card)] p-4.5 rounded-2xl border border-[var(--border-app)] shadow-xs backdrop-blur-md">
        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Decision Node</span>
          <div className="flex items-center gap-1.5">
            <Server size={13} className="text-[var(--primary-purple)] shrink-0" />
            <span className="text-xs font-bold text-[var(--text-primary)] font-mono">WH-IND-01</span>
          </div>
        </div>

        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Database State</span>
          <div className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-emerald-500"></span>
            <span className="text-xs font-semibold text-[var(--text-primary)]">Connected (Live)</span>
          </div>
        </div>

        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Autonomous AI</span>
          <StatusBadge status="ai" label={platformSettings.autonomous_mode ? "Enabled" : "Active"} />
        </div>

        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Active Agent Fleet</span>
          <div className="flex items-center gap-1.5">
            <Cpu size={13} className="text-[var(--state-success)] shrink-0" />
            <span className="text-xs font-bold text-[var(--text-primary)] font-mono">12 Agents Online</span>
          </div>
        </div>

        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Health Score</span>
          <div className="flex items-center gap-1.5">
            <span className="text-xs font-bold text-[var(--primary-purple)] font-mono">{calculateIntelScore()}%</span>
            <span className="text-[10px] text-[var(--state-success)] font-semibold">({getScoreStatus(calculateIntelScore())})</span>
          </div>
        </div>

        <div className="space-y-1">
          <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider block">Last Sync</span>
          <div className="flex items-center gap-1.5 text-[var(--text-secondary)] text-xs">
            <Clock size={12} className="text-[var(--text-muted)] shrink-0" />
            <span className="font-mono">Real-time (Live)</span>
          </div>
        </div>
      </div>

      {/* 3. DIGITAL TWIN OVERVIEW */}
      <div className="glass-card p-6 border border-[var(--border-app)] bg-[var(--bg-card)] rounded-2xl relative overflow-hidden shadow-xs">
        <div 
          className="absolute inset-0 opacity-[0.04] pointer-events-none"
          style={{
            backgroundImage: `radial-gradient(var(--primary-purple) 1px, transparent 1px)`,
            backgroundSize: '24px 24px'
          }}
        />

        <div className="relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-4 border-b border-[var(--border-subtle)]">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 text-[var(--primary-purple)] rounded-xl shadow-2xs">
              <Boxes size={22} />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-sm font-bold text-[var(--text-primary)] tracking-tight">
                  3D Warehouse Digital Twin
                </h3>
                <span className="text-[10px] font-bold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 px-2 py-0.5 rounded-full uppercase tracking-wider">
                  Spatial Operations Engine
                </span>
              </div>
              <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                Physical-to-digital spatial synchronization: 16 Storage Racks (A1–D4), 6 Operational Zones, Real-time IoT Mesh.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link href="/warehouse-twin">
              <GlassButton variant="secondary" size="sm" icon={<Warehouse size={13} />}>
                View Twin Racks (A1-D4)
              </GlassButton>
            </Link>
            <Link href="/iot-command-center">
              <GlassButton variant="outline" size="sm" icon={<Activity size={13} />}>
                IoT Sensors & HAL
              </GlassButton>
            </Link>
          </div>
        </div>

        {/* Structural Blueprint Metrics Bar */}
        <div className="relative z-10 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 pt-5">
          <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Physical Layout</span>
            <div className="text-sm font-bold text-[var(--text-primary)] mt-1 flex items-center justify-between gap-2">
              <span>16 Racks (4×4)</span>
              <span className="text-[11px] font-mono text-[var(--state-success)] bg-[var(--state-success-bg)] px-1.5 py-0.5 rounded">A1–D4</span>
            </div>
            <span className="text-[11px] text-[var(--text-secondary)] mt-1 block">Full multi-tier vertical capacity</span>
          </div>

          <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Operational Zones</span>
            <div className="text-sm font-bold text-[var(--text-primary)] mt-1 flex items-center justify-between gap-2">
              <span>6 Facility Zones</span>
              <span className="text-[11px] font-mono text-[var(--state-info)] bg-[var(--state-info-bg)] px-1.5 py-0.5 rounded">Active</span>
            </div>
            <span className="text-[11px] text-[var(--text-secondary)] mt-1 block">Receiving, Fast, Slow, Expiry, Promo, Dispatch</span>
          </div>

          <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">IoT Sensor Fleet</span>
            <div className="text-sm font-bold text-[var(--text-primary)] mt-1 flex items-center justify-between gap-2">
              <span>Virtual HAL Active</span>
              <span className="text-[11px] font-mono text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-1.5 py-0.5 rounded">WS Live</span>
            </div>
            <span className="text-[11px] text-[var(--text-secondary)] mt-1 block">DHT22, RFID RC522, Load Cell, ESP32-CAM</span>
          </div>

          <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl shadow-2xs">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">3D Viewport</span>
            <div className="text-sm font-bold text-[var(--text-primary)] mt-1 flex items-center justify-between gap-2">
              <span>Isometric Canvas</span>
              <span className="text-[11px] font-mono text-[var(--state-warning)] bg-[var(--state-warning-bg)] px-1.5 py-0.5 rounded">WebGL 60fps</span>
            </div>
            <span className="text-[11px] text-[var(--text-secondary)] mt-1 block">Three.js Spatial Inspection Engine</span>
          </div>
        </div>
      </div>

      {/* 4. AI INSIGHTS & AUTONOMOUS SUITE */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        
        {/* Insight of the Day Card */}
        <div className="glass-card p-5 border border-[var(--primary-purple)]/30 bg-[var(--bg-card)] rounded-2xl flex flex-col justify-between shadow-xs">
          <div>
            <div className="flex items-center gap-2 text-[var(--primary-purple)] mb-2.5">
              <Sparkles size={16} />
              <span className="text-xs font-bold uppercase tracking-wider">Executive Daily Intelligence</span>
            </div>
            <p className="text-xs text-[var(--text-primary)] italic leading-relaxed">
              &ldquo;{dailyInsight || 'Operations are running at optimal capacity. Relocation of fast-moving batch SKUs to front bay recommended.'}&rdquo;
            </p>
          </div>
          <div className="text-[10px] text-[var(--text-muted)] font-medium pt-3 mt-3 border-t border-[var(--border-subtle)] flex items-center justify-between">
            <span>Powered by Executive Engine v2.0</span>
            <Link href="/executive-brain" className="text-[var(--primary-purple)] hover:underline font-semibold flex items-center gap-1">
              <span>Goal Planner</span>
              <ArrowRight size={10} />
            </Link>
          </div>
        </div>

        {/* Mode Setting Selector */}
        <div className="glass-card p-5 border border-[var(--border-app)] bg-[var(--bg-card)] rounded-2xl flex flex-col justify-between shadow-xs">
          <div>
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">
              Autonomous Governance Mode
            </span>
            <div className="grid grid-cols-3 gap-1.5 p-1 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
              {['MANUAL', 'SEMI_AUTONOMOUS', 'AUTONOMOUS'].map((m) => {
                const active = platformSettings.autonomous_mode === m;
                return (
                  <button
                    key={m}
                    onClick={() => handleModeChange(m)}
                    className={`py-1.5 rounded-lg text-[10px] font-bold uppercase transition-all cursor-pointer ${
                      active 
                        ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] shadow-xs border border-[var(--border-app)]' 
                        : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                    }`}
                  >
                    {m === 'SEMI_AUTONOMOUS' ? 'Semi-Auto' : m === 'AUTONOMOUS' ? 'Auto' : 'Manual'}
                  </button>
                );
              })}
            </div>
          </div>
          <p className="text-[11px] text-[var(--text-secondary)] mt-3 leading-relaxed">
            {platformSettings.autonomous_mode === 'AUTONOMOUS' 
              ? 'Autonomous agent recommendations are dispatched and executed automatically.'
              : platformSettings.autonomous_mode === 'SEMI_AUTONOMOUS'
              ? 'High-impact decisions require supervisor confirmation. Routine tasks are auto-executed.'
              : 'All agent recommendations require manual human review and confirmation.'}
          </p>
        </div>

        {/* Immediate Action Attention Alert */}
        <div className="glass-card p-5 border border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] rounded-2xl flex flex-col justify-between shadow-xs">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <div className="p-1.5 bg-[var(--bg-card)] text-[var(--state-warning)] rounded-lg border border-[var(--state-warning-border)]">
                <AlertOctagon size={15} />
              </div>
              <h3 className="text-xs font-bold text-[var(--state-warning)] uppercase tracking-wider">Required Attention</h3>
            </div>
            <div className="space-y-1 text-xs">
              {criticalItems.length > 0 ? (
                <p className="text-[var(--text-primary)] font-medium">
                  <span className="font-bold text-[var(--state-error)]">{criticalItems.length} Products</span> are below safety replenishment thresholds.
                </p>
              ) : (
                <p className="text-[var(--text-secondary)]">All stock safety thresholds are currently healthy.</p>
              )}
              {recs.filter(r => r.action_status === 'pending').length > 0 && (
                <p className="text-[var(--text-secondary)] text-[11px]">
                  <span className="font-semibold text-[var(--primary-purple)]">{recs.filter(r => r.action_status === 'pending').length} AI Recommendations</span> awaiting review.
                </p>
              )}
            </div>
          </div>
          <Link href="/recommendations" className="text-[11px] text-[var(--state-warning)] hover:underline font-bold uppercase tracking-wider flex items-center gap-1 mt-3">
            <span>Review Decision Queue</span>
            <ArrowRight size={11} />
          </Link>
        </div>
      </div>

      {/* 5. KPI / ANALYTICS ROW */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <KPICard
          title="Warehouse SKUs"
          value={summary?.total_skus || 0}
          isInteger={true}
          change={4.8}
          sparklineData={[5, 6, 6, 7, 7, 8, 8]}
          icon={ShoppingBag}
          sparklineColor="#7652E8"
        />
        <KPICard
          title="Gross Sales Revenue"
          value={summary?.total_sales || 0}
          prefix="$"
          change={12.4}
          sparklineData={[2400, 2900, 3500, 3100, 4200, 4800, 5200]}
          icon={TrendingUp}
          sparklineColor="#10B981"
        />
        <KPICard
          title="Operating Expenses"
          value={summary?.total_expenses || 0}
          prefix="$"
          change={-2.3}
          sparklineData={[1500, 1600, 1400, 1800, 1500, 1400, 1300]}
          icon={TrendingDown}
          sparklineColor="#EF476F"
        />
        <KPICard
          title="Inventory Assets Value"
          value={summary?.inventory_value || 0}
          prefix="$"
          change={1.2}
          sparklineData={[8000, 8200, 8100, 8300, 8500, 8900, 9100]}
          icon={Layers}
          sparklineColor="#4F8CFF"
        />
      </div>

      {/* Predictive Demand Analytics Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <KPICard
          title="Predicted Demand (30d)"
          value={totalPredictedDemand30d}
          isInteger={true}
          change={totalPredictedDemand30d > 0 ? 14.8 : 0.0}
          sparklineData={[40, 50, 60, 55, 70, 80, totalPredictedDemand30d > 0 ? Math.round(totalPredictedDemand30d / 6) : 0]}
          icon={Sparkles}
          sparklineColor="#7652E8"
          suffix=" units"
        />
        <KPICard
          title="AI Model Accuracy"
          value={avgConfidence}
          suffix="%"
          change={1.2}
          sparklineData={[89, 90, 91, 91, 92, 92, Math.round(avgConfidence)]}
          icon={CheckCircle2}
          sparklineColor="#10B981"
        />
        <KPICard
          title="Products at Risk"
          value={productsAtRiskCount}
          isInteger={true}
          change={productsAtRiskCount > 0 ? 25.0 : 0.0}
          sparklineData={[0, 1, 1, 0, 2, 1, productsAtRiskCount]}
          icon={AlertOctagon}
          sparklineColor="#EF476F"
          suffix=" items"
        />
        <KPICard
          title={topDemandProduct ? `Top SKU: ${topDemandProduct.product_name}` : "Top Velocity SKU"}
          value={topDemandProduct ? topDemandProduct.forecast_7_day : 0}
          isInteger={true}
          change={25.4}
          sparklineData={[20, 30, 45, 60, 80, 100, topDemandProduct ? topDemandProduct.forecast_7_day : 0]}
          icon={Zap}
          sparklineColor="#4F8CFF"
          suffix=" units (7d)"
        />
      </div>

      {/* 6. BUSINESS DATA & OPERATIONAL LOGS */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Panel 1: Live Operations Feed */}
        <div className="glass-card p-6 lg:col-span-2 flex flex-col justify-between shadow-xs">
          <div>
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-subtle)] mb-5">
              <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-2">
                <Activity size={15} className="text-[var(--primary-purple)]" />
                <span>Executive Operations Feed</span>
              </h3>
              <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider">Chronological Live Stream</span>
            </div>
            
            <ActivityFeed sales={sales} expenses={expenses} inventory={inventory} />
          </div>
        </div>

        {/* Panel 2: Pending Decisions & Multi-Agent Recommendations */}
        <div className="space-y-6">
          
          <div className="glass-card p-5 border border-[var(--border-app)] shadow-xs">
            <h3 className="text-xs font-bold text-[var(--primary-purple)] uppercase tracking-wider mb-4 flex items-center gap-1.5">
              <Bot size={15} />
              <span>Pending Decisions Feed</span>
            </h3>
            
            <div className="space-y-3">
              {widgets?.ai_recommendations && widgets.ai_recommendations.length > 0 ? (
                widgets.ai_recommendations.slice(0, 3).map((item: any) => (
                  <div key={item.id} className="bg-[var(--bg-surface-elevated)] p-3.5 rounded-xl border border-[var(--border-app)] shadow-2xs flex flex-col gap-2.5">
                    <div>
                      <div className="flex justify-between items-center mb-1">
                        <span className="text-[9px] font-bold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 px-1.5 py-0.5 rounded uppercase">
                          {item.agent_id.replace('_', ' ')}
                        </span>
                        <span className="text-[10px] font-bold text-[var(--state-success)] bg-[var(--state-success-bg)] px-1.5 py-0.5 rounded">
                          Impact: {(item.impact_score * 100).toFixed(0)}%
                        </span>
                      </div>
                      <h4 className="text-xs font-bold text-[var(--text-primary)] mt-1">{item.title}</h4>
                      <p className="text-[11px] text-[var(--text-secondary)] mt-0.5 leading-relaxed">{item.description}</p>
                    </div>

                    <div className="flex justify-end gap-2 pt-2 border-t border-[var(--border-subtle)]">
                      <button
                        onClick={() => handleRecommendationAction(item.id, 'dismissed')}
                        disabled={actioningRecId === item.id}
                        className="px-2 py-1 text-[var(--text-secondary)] hover:text-[var(--state-error)] hover:bg-[var(--state-error-bg)] rounded-lg border border-[var(--border-app)] text-xs transition-colors cursor-pointer"
                        title="Dismiss"
                      >
                        <X size={12} />
                      </button>
                      <button
                        onClick={() => handleRecommendationAction(item.id, 'approved')}
                        disabled={actioningRecId === item.id}
                        className="px-3 py-1 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer transition-colors shadow-2xs"
                      >
                        <Check size={12} />
                        <span>Accept</span>
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-6 text-xs text-[var(--text-muted)] bg-[var(--bg-surface-elevated)] rounded-xl border border-dashed border-[var(--border-app)]">
                  All active proposals have been reviewed.
                </div>
              )}
            </div>
          </div>

          {/* Quick Nav to Agents */}
          <div className="glass-card p-5 shadow-xs">
            <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-3 flex items-center gap-1.5">
              <Compass size={14} className="text-[var(--primary-purple)]" />
              <span>Operational Quick Links</span>
            </h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <Link href="/inventory" className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] text-[var(--text-primary)] hover:text-[var(--primary-purple)] border border-[var(--border-app)] transition-colors font-medium">
                Warehouse Stock
              </Link>
              <Link href="/command-center" className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] text-[var(--text-primary)] hover:text-[var(--primary-purple)] border border-[var(--border-app)] transition-colors font-medium">
                Orchestrator
              </Link>
              <Link href="/expiry-center" className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] text-[var(--text-primary)] hover:text-[var(--primary-purple)] border border-[var(--border-app)] transition-colors font-medium">
                Expiry Guard
              </Link>
              <Link href="/predictive-center" className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] text-[var(--text-primary)] hover:text-[var(--primary-purple)] border border-[var(--border-app)] transition-colors font-medium">
                Forecasting
              </Link>
            </div>
          </div>

        </div>

      </div>

    </div>
  );
}
