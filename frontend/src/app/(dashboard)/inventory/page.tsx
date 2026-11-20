'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { 
  Warehouse, 
  Settings, 
  X, 
  AlertTriangle, 
  Search, 
  Layers, 
  Compass,
  CheckCircle2
} from 'lucide-react';

export default function InventoryPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager', 'staff'].includes(user.role);
  const { success, error: toastError } = useToast();

  const [inventory, setInventory] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedItem, setSelectedItem] = useState<any>(null);
  const [adjustmentValue, setAdjustmentValue] = useState('');
  const [reorderValue, setReorderValue] = useState('');
  const [error, setError] = useState('');
  const [actionType, setActionType] = useState<'adjust' | 'settings'>('adjust');
  
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'optimal' | 'low'>('all');
  const [activeAisle, setActiveAisle] = useState<string | null>(null);

  const fetchInventory = async () => {
    try {
      setLoading(true);
      const [invData, prodData] = await Promise.all([
        api.inventory.list(),
        api.products.list()
      ]);
      setInventory(invData);
      setProducts(prodData);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInventory();
  }, []);

  const openAdjustModal = (item: any, type: 'adjust' | 'settings') => {
    setSelectedItem(item);
    setActionType(type);
    setAdjustmentValue('');
    setReorderValue(item.reorder_point.toString());
    setError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItem) return;
    setError('');

    try {
      if (actionType === 'adjust') {
        const value = parseInt(adjustmentValue);
        if (isNaN(value)) {
          setError('Please enter a valid integer');
          return;
        }
        await api.inventory.adjust(selectedItem.product_id, value);
        success(`Stock adjusted successfully: ${value > 0 ? '+' : ''}${value} units for ${selectedItem.product?.name}`);
      } else {
        const point = parseInt(reorderValue);
        if (isNaN(point) || point < 0) {
          setError('Reorder point must be zero or positive');
          return;
        }
        await api.inventory.update(selectedItem.product_id, { reorder_point: point });
        success(`Safety threshold updated to ${point} for ${selectedItem.product?.name}`);
      }
      setModalOpen(false);
      fetchInventory();
    } catch (err: any) {
      setError(err.message || 'Action failed');
      toastError(err.message || 'Action failed');
    }
  };

  const aisles = [
    { code: 'A', name: 'Aisle A (Beverages)', status: 'Warning', utilized: 82, color: 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]' },
    { code: 'B', name: 'Aisle B (Groceries)', status: 'Healthy', utilized: 64, color: 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]' },
    { code: 'C', name: 'Aisle C (Snacks)', status: 'Critical', utilized: 95, color: 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]' },
    { code: 'D', name: 'Aisle D (Supplies)', status: 'Healthy', utilized: 28, color: 'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)]' }
  ];

  const filteredInventory = inventory.filter(item => {
    const matchesSearch = item.product?.name.toLowerCase().includes(search.toLowerCase()) ||
                          item.product?.sku.toLowerCase().includes(search.toLowerCase());
    
    const isLow = item.quantity_on_hand <= item.reorder_point;
    const matchesStatus = statusFilter === 'all' || 
                          (statusFilter === 'low' && isLow) || 
                          (statusFilter === 'optimal' && !isLow);

    let matchesAisle = true;
    if (activeAisle) {
      const cat = item.product?.category?.toLowerCase() || '';
      if (activeAisle === 'A') matchesAisle = cat.includes('bever');
      if (activeAisle === 'B') matchesAisle = cat.includes('groc') || cat.includes('food');
      if (activeAisle === 'C') matchesAisle = cat.includes('snack') || cat.includes('sweet');
      if (activeAisle === 'D') matchesAisle = !cat.includes('bever') && !cat.includes('groc') && !cat.includes('food') && !cat.includes('snack');
    }

    return matchesSearch && matchesStatus && matchesAisle;
  });

  return (
    <div className="space-y-8 pb-12">
      
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
            <Warehouse size={18} />
          </div>
          <span>Autonomous Inventory Cockpit</span>
        </h2>
        <p className="text-xs text-[var(--text-secondary)] mt-1">
          Real-time aisle storage utilization, safety limits audits, and stock replenishment.
        </p>
      </div>

      {/* COCKPIT WIDGETS: Density Map & Ring Indicators */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Aisle Occupancy Dials */}
        <div className="glass-card p-6 lg:col-span-2 space-y-6">
          <div className="flex justify-between items-center pb-3 border-b border-[var(--border-subtle)]">
            <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5">
              <Compass size={14} className="text-[var(--primary-purple)]" />
              <span>Aisle Occupancy Index</span>
            </h3>
            <span className="text-[10px] text-[var(--text-muted)] font-bold uppercase">Dynamic Capacity Sensors</span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {aisles.map((aisle) => (
              <button
                key={aisle.code}
                onClick={() => setActiveAisle(activeAisle === aisle.code ? null : aisle.code)}
                className={`p-4 rounded-xl border flex flex-col items-center justify-between gap-3 text-center transition-all cursor-pointer ${
                  activeAisle === aisle.code 
                    ? 'border-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] shadow-sm' 
                    : aisle.color
                }`}
              >
                <div className="relative flex items-center justify-center">
                  <svg className="w-16 h-16 transform -rotate-90">
                    <circle cx="32" cy="32" r="28" stroke="var(--border-app)" strokeWidth="4" fill="transparent" />
                    <circle 
                      cx="32" 
                      cy="32" 
                      r="28" 
                      stroke="currentColor" 
                      strokeWidth="4" 
                      fill="transparent" 
                      strokeDasharray={175} 
                      strokeDashoffset={175 - (175 * aisle.utilized) / 100} 
                      className="transition-all duration-1000"
                    />
                  </svg>
                  <span className="absolute text-xs font-mono font-black text-[var(--text-primary)]">{aisle.utilized}%</span>
                </div>
                <div>
                  <span className="text-[11px] font-bold block uppercase tracking-wider text-[var(--text-primary)]">{aisle.code} Aisle</span>
                  <span className="text-[10px] font-medium block mt-0.5">{aisle.status} Status</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Heat Map grid */}
        <div className="glass-card p-6">
          <div className="flex justify-between items-center pb-3 border-b border-[var(--border-subtle)] mb-5">
            <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5">
              <Layers size={14} className="text-[var(--state-info)]" />
              <span>Storage Density Heatmap</span>
            </h3>
            <span className="text-[10px] text-[var(--state-info)] font-bold">Grid V1</span>
          </div>

          <div className="grid grid-cols-4 gap-2 h-44">
            {Array.from({ length: 16 }).map((_, idx) => {
              const row = String.fromCharCode(65 + Math.floor(idx / 4));
              const col = (idx % 4) + 1;
              const cellCode = `${row}${col}`;
              
              let color = 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]';
              if (idx === 2 || idx === 11 || idx === 14) color = 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]';
              else if (idx === 4 || idx === 5 || idx === 10) color = 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)] text-[var(--state-warning)]';

              return (
                <div 
                  key={idx} 
                  className={`border rounded-lg flex flex-col items-center justify-center text-[11px] font-mono font-bold transition-all hover:scale-105 select-none ${color}`}
                  title={`Storage Bay ${cellCode}`}
                >
                  {cellCode}
                </div>
              );
            })}
          </div>
        </div>

      </div>

      {/* FILTER & DATA TABLE CONTROLLER */}
      <div className="glass-card p-6">
        
        {/* Table Toolbar */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          
          {/* Quick Search */}
          <div className="relative w-full max-w-xs">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--text-muted)]">
              <Search size={13} />
            </div>
            <input
              type="text"
              className="w-full h-9 pl-9 pr-4 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
              placeholder="Search SKU or Product..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          {/* Status Segment controls */}
          <div className="flex items-center gap-3 w-full sm:w-auto flex-wrap">
            <div className="flex bg-[var(--bg-surface-elevated)] p-1 rounded-xl border border-[var(--border-app)] w-full sm:w-auto">
              {[
                { id: 'all', label: 'All Items' },
                { id: 'optimal', label: 'Optimal' },
                { id: 'low', label: 'Low Stock' }
              ].map((pill) => (
                <button
                  key={pill.id}
                  onClick={() => setStatusFilter(pill.id as any)}
                  className={`px-3 py-1 text-[11px] font-bold rounded-lg cursor-pointer transition-all ${
                    statusFilter === pill.id 
                      ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] border border-[var(--border-app)] shadow-2xs' 
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {pill.label}
                </button>
              ))}
            </div>

            {activeAisle && (
              <button 
                onClick={() => setActiveAisle(null)} 
                className="px-2.5 py-1.5 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 text-[var(--primary-purple)] rounded-lg text-[10px] font-bold uppercase tracking-wider hover:opacity-80 transition-all cursor-pointer"
              >
                Clear Aisle {activeAisle}
              </button>
            )}
          </div>
        </div>

        {/* Loading state */}
        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Product Name</th>
                  <th className="py-3.5 px-4">SKU</th>
                  <th className="py-3.5 px-4">Stock Status</th>
                  <th className="py-3.5 px-4 text-right">Available Stock</th>
                  <th className="py-3.5 px-4 text-right">Reorder Threshold</th>
                  <th className="py-3.5 px-4 text-right">Last Audited</th>
                  {isWritable && <th className="py-3.5 px-4 text-right">Stock Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {filteredInventory.length > 0 ? (
                  filteredInventory.map((item) => {
                    const isLow = item.quantity_on_hand <= item.reorder_point;
                    return (
                      <tr key={item.id} className={`hover:bg-[var(--bg-table-row-hover)] transition-colors ${isLow ? 'bg-[var(--state-error-bg)]/20' : ''}`}>
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">{item.product?.name}</td>
                        <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">{item.product?.sku}</td>
                        <td className="py-3.5 px-4">
                          {isLow ? (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-[var(--state-error)] bg-[var(--state-error-bg)] border border-[var(--state-error-border)] px-2.5 py-0.5 rounded-full">
                              <AlertTriangle size={11} />
                              <span>Low Stock</span>
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-[var(--state-success)] bg-[var(--state-success-bg)] border border-[var(--state-success-border)] px-2.5 py-0.5 rounded-full">
                              <CheckCircle2 size={11} />
                              <span>Optimal</span>
                            </span>
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--text-primary)]">{item.quantity_on_hand}</td>
                        <td className="py-3.5 px-4 text-right font-mono text-[var(--text-secondary)]">{item.reorder_point}</td>
                        <td className="py-3.5 px-4 text-right text-[var(--text-secondary)]">{new Date(item.last_updated).toLocaleDateString()}</td>
                        {isWritable && (
                          <td className="py-3.5 px-4 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                onClick={() => openAdjustModal(item, 'adjust')}
                                className="px-2.5 py-1 bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] hover:text-[var(--primary-purple)] border border-[var(--border-app)] rounded-lg text-[11px] font-semibold text-[var(--text-primary)] transition-colors cursor-pointer"
                              >
                                Adjust
                              </button>
                              {['admin', 'manager'].includes(user.role) && (
                                <button
                                  onClick={() => openAdjustModal(item, 'settings')}
                                  className="p-1.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] rounded-lg border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
                                  title="Threshold settings"
                                  aria-label={`Settings for ${item.product?.name}`}
                                >
                                  <Settings size={13} />
                                </button>
                              )}
                            </div>
                          </td>
                        )}
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-[var(--text-muted)]">No inventory entries available matching selected filters.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Action Modal */}
      {modalOpen && selectedItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">
                {actionType === 'adjust' ? 'Adjust Stock Units' : 'Edit Safety Threshold'}
              </h3>
              <button onClick={() => setModalOpen(false)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer">
                <X size={16} />
              </button>
            </div>

            <div className="mb-4 p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
              <span className="text-[10px] text-[var(--text-muted)] font-bold block uppercase">Product Selection</span>
              <span className="text-xs font-semibold text-[var(--text-primary)] block mt-1">{selectedItem.product?.name}</span>
              <span className="text-[10px] text-[var(--text-secondary)] font-mono mt-0.5 block">{selectedItem.product?.sku}</span>
            </div>

            {error && (
              <div className="mb-4 rounded-xl bg-[var(--state-error-bg)] border border-[var(--state-error-border)] p-3 text-xs text-[var(--state-error)] font-medium">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {actionType === 'adjust' ? (
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-2">
                    Adjustment Quantity
                  </label>
                  <input
                    type="number"
                    value={adjustmentValue}
                    onChange={(e) => setAdjustmentValue(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="e.g. 50 (to add) or -20 (to remove)"
                    required
                  />
                  <span className="text-[11px] text-[var(--text-muted)] mt-2 block">
                    Use positive values for stock replenishment, negative for audits/write-offs.
                  </span>
                </div>
              ) : (
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-2">
                    Reorder safety limit
                  </label>
                  <input
                    type="number"
                    value={reorderValue}
                    onChange={(e) => setReorderValue(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="10"
                    required
                  />
                  <span className="text-[11px] text-[var(--text-muted)] mt-2 block">
                    Alert triggers once stock levels drop to or below this count.
                  </span>
                </div>
              )}

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm transition-all"
              >
                Apply Updates
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
