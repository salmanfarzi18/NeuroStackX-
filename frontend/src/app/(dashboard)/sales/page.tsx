'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer
} from 'recharts';
import { 
  TrendingUp, 
  Plus, 
  X, 
  Search, 
  Calendar, 
  Activity, 
  ShoppingBag
} from 'lucide-react';

const SALES_PAGE_SIZE = 50;

export default function SalesPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager'].includes(user.role);
  const { success, error: toastError } = useToast();
  const chartTheme = useChartTheme();

  const [sales, setSales] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [inventory, setInventory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [ledgerPage, setLedgerPage] = useState(1);

  // Form states
  const [productId, setProductId] = useState('');
  const [quantity, setQuantity] = useState('1');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [salesData, prodsData, invData] = await Promise.all([
        api.sales.list(),
        api.products.list(),
        api.inventory.list()
      ]);
      setSales(salesData);
      setProducts(prodsData);
      setInventory(invData);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const openSaleModal = () => {
    setProductId(products[0]?.id || '');
    setQuantity('1');
    setError('');
    setModalOpen(true);
  };

  const getSelectedProductStock = () => {
    if (!productId) return 0;
    const inv = inventory.find(i => i.product_id === parseInt(productId));
    return inv ? inv.quantity_on_hand : 0;
  };

  const getSelectedProductPrice = () => {
    if (!productId) return 0;
    const prod = products.find(p => p.id === parseInt(productId));
    return prod ? parseFloat(prod.price) : 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    const pid = parseInt(productId);
    const qty = parseInt(quantity);
    const stock = getSelectedProductStock();

    if (!pid || !qty || qty <= 0) {
      setError('Please select a product and valid positive quantity.');
      return;
    }

    if (qty > stock) {
      setError(`Insufficient inventory stock. Only ${stock} units available.`);
      return;
    }

    try {
      await api.sales.create({ product_id: pid, quantity: qty });
      success(`Sale posted successfully: ${qty} units of ${products.find(p => p.id === pid)?.name}`);
      setModalOpen(false);
      fetchData();
    } catch (err: any) {
      setError(err.message || 'Failed to post sale transaction');
      toastError(err.message || 'Failed to post sale transaction');
    }
  };

  const monthlyAggregates = sales.reduce((acc: any, curr: any) => {
    const key = curr.sale_date.slice(0, 7);
    acc[key] = (acc[key] || 0) + parseFloat(curr.total_price);
    return acc;
  }, {});

  const barChartData = Object.keys(monthlyAggregates).sort().map(key => ({
    month: new Date(`${key}-01T00:00:00+05:30`).toLocaleDateString('en-IN', { month: 'short', year: '2-digit', timeZone: 'Asia/Kolkata' }),
    revenue: monthlyAggregates[key]
  }));

  const salesByProduct = sales.reduce((acc: any, curr: any) => {
    const pid = curr.product_id;
    acc[pid] = (acc[pid] || 0) + curr.quantity;
    return acc;
  }, {});

  const topSelling = Object.keys(salesByProduct)
    .map(id => {
      const prod = products.find(p => p.id === parseInt(id));
      return {
        name: prod ? prod.name : 'Unknown SKU',
        category: prod ? prod.category : 'General',
        units: salesByProduct[id],
        revenue: prod ? parseFloat(prod.price) * salesByProduct[id] : 0
      };
    })
    .sort((a, b) => b.units - a.units)
    .slice(0, 3);

  const totalRevSum = sales.reduce((acc, curr) => acc + parseFloat(curr.total_price), 0);
  const unitsSold = sales.reduce((total, sale) => total + sale.quantity, 0);
  const avgOrderVal = sales.length > 0 ? totalRevSum / sales.length : 0;

  const filteredSales = sales.filter(s => 
    s.product?.name.toLowerCase().includes(search.toLowerCase()) ||
    s.product?.sku.toLowerCase().includes(search.toLowerCase())
  );
  const pageCount = Math.max(1, Math.ceil(filteredSales.length / SALES_PAGE_SIZE));
  const currentPage = Math.min(ledgerPage, pageCount);
  const startRow = (currentPage - 1) * SALES_PAGE_SIZE;
  const visibleSales = filteredSales.slice(startRow, startRow + SALES_PAGE_SIZE);

  return (
    <div className="space-y-8 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <TrendingUp size={18} />
            </div>
            <span>Sales Operations Ledger</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Audit historic sales volume, transaction totals, and unit velocities.
          </p>
        </div>
        {isWritable && (
          <button
            onClick={openSaleModal}
            className="px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-[0.98] transition-all"
          >
            <Plus size={15} />
            <span>Record Transaction</span>
          </button>
        )}
      </div>

      {/* KPI TILE SUMMARY CARDS */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Total Aggregated Revenue</span>
          <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1.5 font-mono">₹{totalRevSum.toFixed(2)}</h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Average Transaction Value</span>
          <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1.5 font-mono">₹{avgOrderVal.toFixed(2)}</h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Transaction Volumes</span>
          <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1.5 font-mono">{sales.length.toLocaleString('en-IN')} sales</h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Units Sold</span>
          <h4 className="text-2xl font-black text-[var(--state-success)] mt-1.5 font-mono">{unitsSold.toLocaleString('en-IN')}</h4>
        </div>
      </div>

      {/* MIDDLE SECTION: MONTHLY TREND & TOP PRODUCTS */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Monthly performance bars */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <Activity size={15} className="text-[var(--primary-purple)]" />
            <span>Monthly Revenue Outflow Performance</span>
          </h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barChartData} margin={{ top: 10, right: 15, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                <XAxis dataKey="month" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} tickLine={false} />
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  labelStyle={chartTheme.tooltipLabelStyle}
                />
                <Bar dataKey="revenue" fill={chartTheme.colors[0]} radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Top selling product tiles */}
        <div className="glass-card p-6 flex flex-col justify-between">
          <div>
            <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-5 flex items-center gap-2">
              <ShoppingBag size={15} className="text-[var(--state-info)]" />
              <span>Top Velocity Products</span>
            </h3>

            <div className="space-y-3">
              {topSelling.length === 0 && <p className="text-xs text-[var(--text-secondary)]">No sales recorded.</p>}
              {topSelling.map((item, idx) => (
                <div key={idx} className="flex justify-between items-center p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <div>
                    <span className="text-xs font-bold text-[var(--text-primary)] block">{item.name}</span>
                    <span className="text-[10px] text-[var(--text-muted)] uppercase font-bold tracking-wider mt-0.5 block">{item.category}</span>
                  </div>
                  <div className="text-right">
                    <span className="text-xs font-mono font-bold text-[var(--state-success)] block">+{item.units} sold</span>
                    <span className="text-[10px] text-[var(--text-secondary)] font-semibold block mt-0.5">₹{item.revenue.toFixed(0)} Rev</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>

      {/* DAILY LEDGER TABLE */}
      <div className="glass-card p-6">
        
        {/* Toolbar */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div className="relative w-full max-w-xs">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[var(--text-muted)]">
              <Search size={13} />
            </div>
            <input
              type="text"
              className="w-full h-9 pl-9 pr-4 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
              placeholder="Search by Product Name..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setLedgerPage(1);
              }}
            />
          </div>
          <span className="text-[11px] text-[var(--text-muted)] font-bold uppercase tracking-wider">Sales records</span>
        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Transaction ID</th>
                  <th className="py-3.5 px-4">Product Name</th>
                  <th className="py-3.5 px-4">SKU</th>
                  <th className="py-3.5 px-4 text-right">Quantity</th>
                  <th className="py-3.5 px-4 text-right">Unit Price</th>
                  <th className="py-3.5 px-4 text-right">Total Price</th>
                  <th className="py-3.5 px-4 text-right">Transaction Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {filteredSales.length > 0 ? (
                  visibleSales.map((sale) => (
                    <tr key={sale.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="py-3.5 px-4 font-mono text-[var(--primary-purple)] font-semibold">#TRN-{1000 + sale.id}</td>
                      <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">{sale.product?.name}</td>
                      <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">{sale.product?.sku}</td>
                      <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--text-primary)]">{sale.quantity}</td>
                      <td className="py-3.5 px-4 text-right font-mono text-[var(--text-secondary)]">₹{parseFloat(sale.unit_price).toFixed(2)}</td>
                      <td className="py-3.5 px-4 text-right font-semibold font-mono text-[var(--state-success)]">₹{parseFloat(sale.total_price).toFixed(2)}</td>
                      <td className="py-3.5 px-4 text-right text-[var(--text-secondary)]">
                        <div className="flex items-center justify-end gap-1.5">
                          <Calendar size={12} className="text-[var(--text-muted)]" />
                          <span>{new Date(sale.sale_date).toLocaleString()}</span>
                        </div>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-[var(--text-muted)]">No transactions recorded.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
        {!loading && pageCount > 1 && (
          <nav aria-label="Sales ledger pages" className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <span>{startRow + 1}–{startRow + visibleSales.length} of {filteredSales.length.toLocaleString('en-IN')} sales</span>
            <div className="flex gap-2">
              <button type="button" disabled={currentPage === 1} onClick={() => setLedgerPage(currentPage - 1)} className="rounded-lg border border-[var(--border-app)] px-3 py-2 disabled:opacity-40">Previous</button>
              <button type="button" disabled={currentPage === pageCount} onClick={() => setLedgerPage(currentPage + 1)} className="rounded-lg border border-[var(--border-app)] px-3 py-2 disabled:opacity-40">Next</button>
            </div>
          </nav>
        )}
      </div>

      {/* Transaction Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">Record Sales Outflow</h3>
              <button onClick={() => setModalOpen(false)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer">
                <X size={16} />
              </button>
            </div>

            {error && (
              <div className="mb-4 rounded-xl bg-[var(--state-error-bg)] border border-[var(--state-error-border)] p-3 text-xs text-[var(--state-error)] font-medium">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Select Product SKU</label>
                <select
                  value={productId}
                  onChange={(e) => setProductId(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  required
                >
                  {products.map(prod => {
                    const inv = inventory.find(i => i.product_id === prod.id);
                    const stock = inv ? inv.quantity_on_hand : 0;
                    return (
                      <option key={prod.id} value={prod.id}>
                        {prod.name} ({prod.sku}) - Stock: {stock}
                      </option>
                    );
                  })}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Units to Sell</label>
                  <input
                    type="number"
                    min="1"
                    value={quantity}
                    onChange={(e) => setQuantity(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    required
                  />
                </div>
                <div>
                  <span className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Sale Total Price</span>
                  <span className="w-full px-3 py-2 bg-[var(--state-success-bg)] border border-[var(--state-success-border)] rounded-xl text-xs text-[var(--state-success)] font-bold block font-mono">
                    ${(getSelectedProductPrice() * (parseInt(quantity) || 0)).toFixed(2)}
                  </span>
                </div>
              </div>

              <div className="bg-[var(--bg-surface-elevated)] p-3 rounded-xl border border-[var(--border-app)] text-[11px] text-[var(--text-secondary)] space-y-1">
                <div className="flex justify-between">
                  <span>Unit Catalog Price:</span>
                  <span className="font-semibold text-[var(--text-primary)] font-mono">₹{getSelectedProductPrice().toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Inventory Available:</span>
                  <span className={`font-semibold ${getSelectedProductStock() > 0 ? 'text-[var(--state-success)]' : 'text-[var(--state-error)]'}`}>
                    {getSelectedProductStock()} Units
                  </span>
                </div>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm transition-all"
              >
                Post Transaction
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
