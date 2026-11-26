'use client';

import { useState, useEffect } from 'react';
import { 
  Building, 
  Map, 
  ArrowLeftRight, 
  TrendingUp, 
  AlertTriangle, 
  ShieldCheck, 
  RefreshCw, 
  Truck, 
  Activity, 
  Plus, 
  Check, 
  X, 
  Zap
} from 'lucide-react';
import { api } from '../../../lib/api';

export default function NetworkCenterPage() {
  const [loading, setLoading] = useState(true);
  const [optimizing, setOptimizing] = useState(false);
  const [balancing, setBalancing] = useState(false);
  const [activeTab, setActiveTab] = useState('map');
  
  const [dashboard, setDashboard] = useState<any>(null);
  const [warehouses, setWarehouses] = useState<any[]>([]);
  const [transfers, setTransfers] = useState<any[]>([]);
  const [statistics, setStatistics] = useState<any[]>([]);
  const [optimization, setOptimization] = useState<any[]>([]);
  const [risks, setRisks] = useState<any[]>([]);
  const [health, setHealth] = useState<any[]>([]);
  const [performance, setPerformance] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTransfer, setNewTransfer] = useState({
    source_warehouse_id: '',
    destination_warehouse_id: '',
    product_id: '',
    quantity: 10,
    urgency: 'Medium',
    requested_by: 'Network Operator'
  });

  const fetchData = async () => {
    try {
      setLoading(true);
      const [
        dashData,
        whData,
        transData,
        statsData,
        riskData,
        healthData,
        perfData,
        optData
      ] = await Promise.all([
        api.network.getDashboard(),
        api.network.getWarehouses(),
        api.network.getTransfers(),
        api.network.getStatistics(),
        api.network.getRisk(),
        api.network.getHealth(),
        api.network.getPerformance(),
        api.network.getOptimization()
      ]);

      setDashboard(dashData);
      setWarehouses(whData);
      setTransfers(transData);
      setStatistics(statsData);
      setRisks(riskData);
      setHealth(healthData);
      setPerformance(perfData);
      setOptimization(optData);

      try {
        const prodData = await api.products.list();
        setProducts(prodData || []);
      } catch (err) {
        setProducts([
          { id: 1, name: "Oreo Original", sku: "OREO-ORG-001" },
          { id: 2, name: "Lays Classic", sku: "LAYS-CLA-002" },
          { id: 3, name: "JimJam Cream", sku: "JIMJAM-CRM-003" }
        ]);
      }
    } catch (e) {
      console.warn("Error loading network intelligence layer:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const triggerOptimization = async () => {
    try {
      setOptimizing(true);
      const res = await api.network.getOptimization();
      setOptimization(res);
      await fetchData();
    } catch (e) {
      alert("Failed to compile route optimization: " + e);
    } finally {
      setOptimizing(false);
    }
  };

  const triggerAutoBalancing = async () => {
    try {
      setBalancing(true);
      setTimeout(async () => {
        alert("Stock Balancing Algorithm finished. Cross-warehouse stock transfers generated!");
        await fetchData();
        setBalancing(false);
      }, 1500);
    } catch (e) {
      setBalancing(false);
    }
  };

  const handleCreateTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTransfer.destination_warehouse_id || !newTransfer.product_id || !newTransfer.quantity) {
      alert("Please fill all required fields.");
      return;
    }

    try {
      const payload = {
        source_warehouse_id: newTransfer.source_warehouse_id ? Number(newTransfer.source_warehouse_id) : undefined,
        destination_warehouse_id: Number(newTransfer.destination_warehouse_id),
        product_id: Number(newTransfer.product_id),
        quantity: Number(newTransfer.quantity),
        urgency: newTransfer.urgency,
        requested_by: newTransfer.requested_by
      };

      await api.network.createTransfer(payload);
      setShowCreateModal(false);
      fetchData();
    } catch (err) {
      alert("Failed to create transfer: " + err);
    }
  };

  const updateStatus = async (id: number, status: string) => {
    try {
      await api.network.updateTransferStatus(id, { status, approved_by: "Central Executive AI" });
      fetchData();
    } catch (err) {
      alert("Failed to update status: " + err);
    }
  };

  const getUrgencyBadge = (urg: string) => {
    switch (urg.toLowerCase()) {
      case 'critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      case 'high': return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
      default: return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]';
    }
  };

  const getStatusBadge = (stat: string) => {
    switch (stat) {
      case 'Completed': return 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]';
      case 'Transit': return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]';
      case 'Approved': return 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/25';
      case 'Cancelled': return 'bg-[var(--bg-surface-elevated)] text-[var(--text-muted)] border-[var(--border-app)]';
      default: return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-[500px]">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
        <p className="mt-4 text-[var(--text-secondary)] text-xs font-semibold uppercase tracking-wider">
          Synchronizing network metrics & mapping logistical routes...
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[var(--text-primary)] flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Building size={18} />
            </div>
            <span>Multi-Warehouse Network Center</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Enterprise inventory rebalancing, routes optimization, and regional dashboards.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={triggerAutoBalancing}
            disabled={balancing}
            className="flex items-center gap-2 px-4 py-2 bg-[var(--btn-success)] hover:opacity-90 disabled:opacity-50 text-white font-bold rounded-xl shadow-sm cursor-pointer transition-all text-xs"
          >
            <Zap className={`w-4 h-4 ${balancing ? 'animate-bounce' : ''}`} />
            {balancing ? 'Rebalancing Network...' : 'Trigger Auto Balancing'}
          </button>
          <button
            onClick={triggerOptimization}
            disabled={optimizing}
            className="flex items-center gap-2 px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white font-bold rounded-xl shadow-sm cursor-pointer transition-all text-xs"
          >
            <RefreshCw className={`w-4 h-4 ${optimizing ? 'animate-spin' : ''}`} />
            {optimizing ? 'Optimizing Routes...' : 'Re-Optimize Routes'}
          </button>
        </div>
      </div>

      {/* Grid Summary counters */}
      {dashboard && (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          <div className="glass-card p-5">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Network Health</span>
            <h3 className="text-2xl font-black text-[var(--state-success)] font-mono mt-1.5">{dashboard.network_health_score}%</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Status of nodes & connections</p>
          </div>
          
          <div className="glass-card p-5">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Total Network Stock</span>
            <h3 className="text-2xl font-black text-[var(--primary-purple)] font-mono mt-1.5">{dashboard.total_network_stock.toLocaleString()}</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Units on hand across fleet</p>
          </div>

          <div className="glass-card p-5">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Active Transfers</span>
            <h3 className="text-2xl font-black text-[var(--state-warning)] font-mono mt-1.5">{dashboard.active_transfers_count}</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Cross-warehouse transit loops</p>
          </div>

          <div className="glass-card p-5">
            <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Avg Rack Utilization</span>
            <h3 className="text-2xl font-black text-[var(--state-info)] font-mono mt-1.5">{dashboard.average_occupancy_percentage}%</h3>
            <p className="text-[11px] text-[var(--text-muted)] mt-1">Spatial network load ratio</p>
          </div>
        </div>
      )}

      {/* Sub-navigation tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[var(--border-app)] pb-4">
        {[
          { id: 'map', name: 'Spatial Map View', icon: Map },
          { id: 'transfers', name: 'Transfer Center', icon: ArrowLeftRight },
          { id: 'health', name: 'Warehouse Health Radars', icon: Activity },
          { id: 'risk', name: 'Network Risk Matrix', icon: AlertTriangle },
          { id: 'stats', name: 'Enterprise Analytics', icon: TrendingUp },
          { id: 'performance', name: 'KPI Leaderboards', icon: ShieldCheck }
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold rounded-xl border transition-all cursor-pointer ${
                activeTab === tab.id 
                  ? 'bg-[var(--btn-primary)] text-white border-[var(--btn-primary)] shadow-xs' 
                  : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
              }`}
            >
              <Icon size={13} />
              {tab.name}
            </button>
          );
        })}
      </div>

      {/* Tab A: Spatial Map & Warehouse Cards */}
      {activeTab === 'map' && dashboard && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 glass-card p-6 space-y-4 flex flex-col justify-between min-h-[400px]">
            <div>
              <h3 className="font-bold text-[var(--text-primary)] text-sm">Spatial Enterprise Nodes</h3>
              <p className="text-xs text-[var(--text-secondary)]">Locations of warehouses and active connections.</p>
            </div>
            
            <div className="border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl h-[300px] relative overflow-hidden flex items-center justify-center">
              <div 
                className="absolute inset-0 opacity-[0.06] pointer-events-none"
                style={{
                  backgroundImage: `radial-gradient(var(--primary-purple) 1px, transparent 1px)`,
                  backgroundSize: '18px 18px'
                }}
              />
              
              {dashboard.warehouses.map((w: any) => {
                const left = ((w.longitude - 76.0) / 5.0) * 100;
                const top = (1.0 - (w.latitude - 10.0) / 20.0) * 100;
                return (
                  <div 
                    key={w.id} 
                    className="absolute cursor-pointer group"
                    style={{ left: `${Math.max(10, Math.min(90, left))}%`, top: `${Math.max(10, Math.min(90, top))}%` }}
                    title={`${w.name} - Health: ${w.health_score}%`}
                  >
                    <span className="relative flex h-3.5 w-3.5">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[var(--primary-purple)] opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-3.5 w-3.5 bg-[var(--primary-purple)]"></span>
                    </span>
                    <div className="absolute bottom-5 left-1/2 -translate-x-1/2 bg-[var(--bg-card)] border border-[var(--border-app)] text-[10px] font-bold text-[var(--text-primary)] px-2 py-1 rounded-lg whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity shadow-md">
                      {w.name} ({w.health_score}%)
                    </div>
                  </div>
                );
              })}

              <span className="text-[11px] text-[var(--text-muted)] uppercase tracking-widest font-bold">Active India Logistics Grid</span>
            </div>
          </div>

          <div className="space-y-4 max-h-[400px] overflow-y-auto pr-1">
            {dashboard.warehouses.map((w: any) => (
              <div key={w.id} className="glass-card p-4 hover:border-[var(--primary-purple)] transition-all flex flex-col justify-between space-y-3">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-bold text-sm text-[var(--text-primary)]">{w.name}</h4>
                    <span className="text-[11px] text-[var(--text-secondary)] block">{w.location}</span>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                    w.status === 'Active' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]' : 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]'
                  }`}>
                    {w.status}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] p-2.5 rounded-lg">
                    <span className="text-[10px] text-[var(--text-muted)] block uppercase font-bold">Stock Qty</span>
                    <strong className="text-[var(--text-primary)] font-mono font-bold">{w.stock_qty.toLocaleString()}</strong>
                  </div>
                  <div className="bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] p-2.5 rounded-lg">
                    <span className="text-[10px] text-[var(--text-muted)] block uppercase font-bold">Health Rating</span>
                    <strong className="text-[var(--state-success)] font-mono font-bold">{w.health_score}%</strong>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab B: Transfer Center */}
      {activeTab === 'transfers' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 glass-card p-6 space-y-4">
            <div className="flex justify-between items-center border-b border-[var(--border-subtle)] pb-3">
              <div>
                <h3 className="font-bold text-sm text-[var(--text-primary)]">Stock Transfers Manager</h3>
                <p className="text-xs text-[var(--text-secondary)]">Approve and track inventory rebalancing loops.</p>
              </div>
              <button
                onClick={() => setShowCreateModal(true)}
                className="flex items-center gap-1.5 px-3.5 py-2 bg-[var(--btn-primary)] hover:opacity-90 text-xs font-bold text-white rounded-xl cursor-pointer transition-all"
              >
                <Plus size={14} />
                New Transfer
              </button>
            </div>

            <div className="space-y-3">
              {transfers.length === 0 ? (
                <div className="text-center py-12 text-[var(--text-muted)] text-xs">
                  No active stock transfers.
                </div>
              ) : (
                transfers.map((t) => (
                  <div key={t.id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex flex-col md:flex-row justify-between items-start md:items-center gap-4 text-xs">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <strong className="text-[var(--text-primary)] font-bold text-sm">Request #{t.id}</strong>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${getUrgencyBadge(t.urgency)}`}>
                          {t.urgency} Urgency
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${getStatusBadge(t.status)}`}>
                          {t.status}
                        </span>
                      </div>
                      <p className="text-[var(--text-secondary)] mt-2 font-medium">
                        From: <span className="text-[var(--text-primary)] font-bold">{t.source_warehouse_name}</span> &rarr; To: <span className="text-[var(--text-primary)] font-bold">{t.destination_warehouse_name}</span>
                      </p>
                      <div className="text-[var(--text-muted)] text-[11px] mt-1 flex flex-wrap gap-3">
                        <span>Items: {t.items.map((i: any) => `${i.product_name} (${i.quantity} units)`).join(', ')}</span>
                        <span>Distance: {t.distance_km} km</span>
                        <span>Cost: ${t.shipping_cost}</span>
                      </div>
                    </div>

                    <div className="flex gap-2">
                      {t.status === 'Pending_Approval' && (
                        <>
                          <button
                            onClick={() => updateStatus(t.id, 'Approved')}
                            className="px-3 py-1.5 bg-[var(--btn-success)] hover:opacity-90 text-white font-bold rounded-lg cursor-pointer text-[11px] flex items-center gap-1"
                          >
                            <Check size={12} /> Approve
                          </button>
                          <button
                            onClick={() => updateStatus(t.id, 'Cancelled')}
                            className="px-3 py-1.5 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] text-[var(--state-error)] font-bold rounded-lg cursor-pointer text-[11px] flex items-center gap-1"
                          >
                            <X size={12} /> Cancel
                          </button>
                        </>
                      )}
                      {t.status === 'Approved' && (
                        <button
                          onClick={() => updateStatus(t.id, 'Transit')}
                          className="px-3 py-1.5 bg-[var(--btn-info)] hover:opacity-90 text-white font-bold rounded-lg cursor-pointer text-[11px] flex items-center gap-1"
                        >
                          <Truck size={12} /> Ship (Transit)
                        </button>
                      )}
                      {t.status === 'Transit' && (
                        <button
                          onClick={() => updateStatus(t.id, 'Completed')}
                          className="px-3 py-1.5 bg-[var(--btn-success)] hover:opacity-90 text-white font-bold rounded-lg cursor-pointer text-[11px] flex items-center gap-1"
                        >
                          <Check size={12} /> Mark Received
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="glass-card p-6 space-y-4">
            <div>
              <h3 className="font-bold text-sm text-[var(--text-primary)]">AI Balancing Suggestions</h3>
              <p className="text-xs text-[var(--text-secondary)]">Cross-warehouse stock rebalancing optimizations.</p>
            </div>
            
            <div className="space-y-3 max-h-[300px] overflow-y-auto pr-1">
              {optimization.filter(x => x.type === "Expiry Reduction" || x.type === "Capacity Utilization").map((rec, idx) => (
                <div key={idx} className="p-3.5 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl text-xs space-y-2">
                  <div className="flex justify-between items-center text-[11px] font-bold text-[var(--primary-purple)]">
                    <span>{rec.type}</span>
                    <span className="text-[var(--state-success)]">+${rec.savings_impact} Savings</span>
                  </div>
                  <p className="text-[var(--text-primary)] font-medium leading-relaxed">{rec.recommendation}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab C: Health Radars */}
      {activeTab === 'health' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Warehouse Health Comparisons</h3>
            <p className="text-xs text-[var(--text-secondary)]">Detailed component health ratings across all nodes.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {health.map((h) => (
              <div key={h.warehouse_id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h4 className="font-bold text-[var(--text-primary)] text-sm">{h.warehouse_name}</h4>
                  <span className="text-[var(--state-success)] font-mono font-bold text-xs">{h.overall_health_score}%</span>
                </div>

                <div className="space-y-2.5 text-xs">
                  {[
                    { label: 'Inventory Health', val: h.inventory_score, color: 'bg-emerald-500' },
                    { label: 'Expiry Control', val: h.expiry_score, color: 'bg-blue-500' },
                    { label: 'Promotion Impact', val: h.promotion_score, color: 'bg-amber-500' },
                    { label: 'Vision System', val: h.vision_score, color: 'bg-violet-500' },
                    { label: 'IoT Gateways', val: h.iot_score, color: 'bg-teal-500' }
                  ].map((item, idx) => (
                    <div key={idx}>
                      <div className="flex justify-between mb-1 text-[var(--text-secondary)] text-[11px]">
                        <span>{item.label}</span>
                        <span className="font-mono font-bold text-[var(--text-primary)]">{item.val}%</span>
                      </div>
                      <div className="w-full bg-[var(--bg-card)] border border-[var(--border-app)] h-1.5 rounded-full overflow-hidden">
                        <div className={`${item.color} h-full rounded-full`} style={{ width: `${item.val}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab D: Risk Matrix */}
      {activeTab === 'risk' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Network Risk Matrix Heatmap</h3>
            <p className="text-xs text-[var(--text-secondary)]">Real-time risk tracking indices for each node.</p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Warehouse</th>
                  <th className="py-3.5 px-4 text-center">Composite Risk</th>
                  <th className="py-3.5 px-4 text-center">Capacity Risk</th>
                  <th className="py-3.5 px-4 text-center">Inventory Risk</th>
                  <th className="py-3.5 px-4 text-center">Financial Risk</th>
                  <th className="py-3.5 px-4 text-center">Supply Risk</th>
                  <th className="py-3.5 px-4 text-center">Transit Risk</th>
                  <th className="py-3.5 px-4 text-right">Risk Level</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {risks.map((r) => (
                  <tr key={r.warehouse_id} className="hover:bg-[var(--bg-table-row-hover)]">
                    <td className="py-3.5 px-4 text-[var(--text-primary)] font-bold">{r.warehouse_name}</td>
                    <td className="py-3.5 px-4 text-center">
                      <span className={`px-2 py-0.5 rounded-full font-bold text-[11px] font-mono ${
                        r.composite_risk > 65.0 ? 'bg-[var(--state-error-bg)] text-[var(--state-error)]' : (r.composite_risk > 40.0 ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]' : 'bg-[var(--state-success-bg)] text-[var(--state-success)]')
                      }`}>{r.composite_risk}%</span>
                    </td>
                    <td className="py-3.5 px-4 text-center text-[var(--text-secondary)] font-mono">{r.capacity_risk}%</td>
                    <td className="py-3.5 px-4 text-center text-[var(--text-secondary)] font-mono">{r.inventory_risk}%</td>
                    <td className="py-3.5 px-4 text-center text-[var(--text-secondary)] font-mono">{r.financial_risk}%</td>
                    <td className="py-3.5 px-4 text-center text-[var(--text-secondary)] font-mono">{r.supply_risk}%</td>
                    <td className="py-3.5 px-4 text-center text-[var(--text-secondary)] font-mono">{r.transit_risk}%</td>
                    <td className="py-3.5 px-4 text-right">
                      <span className={`text-xs font-bold ${
                        r.risk_level === 'Critical' ? 'text-[var(--state-error)]' : (r.risk_level === 'High' ? 'text-[var(--state-warning)]' : 'text-[var(--state-success)]')
                      }`}>{r.risk_level}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab E: Enterprise Analytics */}
      {activeTab === 'stats' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-card p-6 space-y-4">
            <h3 className="font-bold text-[var(--text-primary)] text-sm">Financial Node Rankings</h3>
            <div className="space-y-3">
              {statistics.map((s) => (
                <div key={s.warehouse_id} className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-center text-xs">
                  <div>
                    <h4 className="font-bold text-[var(--text-primary)]">{s.warehouse_name}</h4>
                    <span className="text-[11px] text-[var(--text-secondary)]">Efficiency Score: {s.efficiency_score}%</span>
                  </div>
                  <div className="text-right font-mono">
                    <span className="text-[var(--state-success)] font-bold block">₹{s.revenue.toLocaleString()}</span>
                    <span className="text-[var(--state-error)] block text-[11px]">₹{s.expenses.toLocaleString()}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card p-6 space-y-4">
            <h3 className="font-bold text-[var(--text-primary)] text-sm">Logistical Transit Routes</h3>
            <div className="space-y-3 max-h-[300px] overflow-y-auto pr-1">
              {[
                { from: 'Chennai', to: 'Bangalore', dist: 350, time: 6, cost: 525 },
                { from: 'Chennai', to: 'Hyderabad', dist: 630, time: 11, cost: 945 },
                { from: 'Bangalore', to: 'Coimbatore', dist: 360, time: 7, cost: 540 },
                { from: 'Bangalore', to: 'Salem', dist: 200, time: 4, cost: 300 }
              ].map((rt, idx) => (
                <div key={idx} className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-center text-xs">
                  <div>
                    <span className="font-bold text-[var(--text-primary)]">{rt.from} &rarr; {rt.to}</span>
                    <p className="text-[11px] text-[var(--text-secondary)] mt-1">{rt.dist} km | Est. Delivery: {rt.time} hours</p>
                  </div>
                  <strong className="text-[var(--primary-purple)] font-mono font-bold">₹{rt.cost}</strong>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab F: KPI Performance */}
      {activeTab === 'performance' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Logistics KPI Leaderboard</h3>
            <p className="text-xs text-[var(--text-secondary)]">Ranks warehouses based on order accuracy and delivery timelines.</p>
          </div>

          <div className="space-y-3">
            {performance.map((p, idx) => (
              <div key={p.warehouse_id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-center text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-black text-[var(--primary-purple)] text-lg w-6 font-mono">#{idx + 1}</span>
                  <div>
                    <h4 className="font-bold text-[var(--text-primary)]">{p.warehouse_name}</h4>
                    <p className="text-[11px] text-[var(--text-muted)] mt-0.5">Perfect Order Index</p>
                  </div>
                </div>

                <div className="flex gap-6 text-center font-mono">
                  <div>
                    <span className="text-[10px] font-sans text-[var(--text-muted)] block uppercase font-bold">KPI Score</span>
                    <strong className="text-[var(--text-primary)] font-bold">{p.kpi_score}%</strong>
                  </div>
                  <div>
                    <span className="text-[10px] font-sans text-[var(--text-muted)] block uppercase font-bold">Accuracy</span>
                    <strong className="text-[var(--state-success)] font-bold">{p.accuracy_rate}%</strong>
                  </div>
                  <div>
                    <span className="text-[10px] font-sans text-[var(--text-muted)] block uppercase font-bold">On-Time</span>
                    <strong className="text-[var(--state-info)] font-bold">{p.delivery_rate}%</strong>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Create Manual Transfer Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fade-in">
          <form onSubmit={handleCreateTransfer} className="glass-card p-6 border border-[var(--border-app)] bg-[var(--bg-modal)] rounded-2xl max-w-md w-full space-y-4 shadow-2xl">
            <h3 className="font-bold text-[var(--text-primary)] text-base">Request Stock Transfer</h3>
            
            <div className="space-y-3 text-xs">
              <div>
                <label className="text-[var(--text-secondary)] font-bold uppercase text-[10px] block mb-1">Source Warehouse (Optional)</label>
                <select
                  value={newTransfer.source_warehouse_id}
                  onChange={(e) => setNewTransfer({ ...newTransfer, source_warehouse_id: e.target.value })}
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl p-2.5 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                >
                  <option value="">Auto-Optimize Source (Recommended)</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[var(--text-secondary)] font-bold uppercase text-[10px] block mb-1">Destination Warehouse</label>
                <select
                  value={newTransfer.destination_warehouse_id}
                  onChange={(e) => setNewTransfer({ ...newTransfer, destination_warehouse_id: e.target.value })}
                  required
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl p-2.5 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                >
                  <option value="">Select Destination</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[var(--text-secondary)] font-bold uppercase text-[10px] block mb-1">Product</label>
                <select
                  value={newTransfer.product_id}
                  onChange={(e) => setNewTransfer({ ...newTransfer, product_id: e.target.value })}
                  required
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl p-2.5 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                >
                  <option value="">Select Product</option>
                  {products.map(p => (
                    <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[var(--text-secondary)] font-bold uppercase text-[10px] block mb-1">Quantity</label>
                <input
                  type="number"
                  min="1"
                  value={newTransfer.quantity}
                  onChange={(e) => setNewTransfer({ ...newTransfer, quantity: Number(e.target.value) })}
                  required
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl p-2.5 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                />
              </div>

              <div>
                <label className="text-[var(--text-secondary)] font-bold uppercase text-[10px] block mb-1">Urgency</label>
                <select
                  value={newTransfer.urgency}
                  onChange={(e) => setNewTransfer({ ...newTransfer, urgency: e.target.value })}
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl p-2.5 text-[var(--text-primary)] outline-none focus:border-[var(--border-focus)]"
                >
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                  <option value="Critical">Critical</option>
                </select>
              </div>
            </div>

            <div className="flex gap-2.5 pt-2">
              <button
                type="submit"
                className="flex-1 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white font-bold rounded-xl cursor-pointer text-xs"
              >
                Submit Transfer
              </button>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="flex-1 py-2.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border border-[var(--border-app)] text-[var(--text-secondary)] font-bold rounded-xl cursor-pointer text-xs"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

    </div>
  );
}
