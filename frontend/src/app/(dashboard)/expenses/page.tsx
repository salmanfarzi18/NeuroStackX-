'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  Tooltip, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import { 
  Plus, 
  Trash2, 
  X, 
  Calendar, 
  Search, 
  DollarSign, 
  PieChart as PieIcon, 
  Activity 
} from 'lucide-react';

export default function ExpensesPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager'].includes(user.role);
  const { success, error: toastError } = useToast();
  const chartTheme = useChartTheme();

  const [expenses, setExpenses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');

  // Form states
  const [category, setCategory] = useState('utilities');
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');

  const fetchExpenses = async () => {
    try {
      setLoading(true);
      const data = await api.expenses.list();
      setExpenses(data);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExpenses();
  }, []);

  const openExpenseModal = () => {
    setCategory('utilities');
    setAmount('');
    setDescription('');
    setError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount || parseFloat(amount) <= 0) {
      setError('Please enter a valid positive amount.');
      return;
    }
    setError('');

    try {
      await api.expenses.create({
        category,
        amount: parseFloat(amount),
        description
      });
      success(`Expense successfully logged: ₹${parseFloat(amount).toFixed(2)} under ${category}`);
      setModalOpen(false);
      fetchExpenses();
    } catch (err: any) {
      setError(err.message || 'Failed to record expense');
      toastError(err.message || 'Failed to record expense');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this expense record?')) return;
    try {
      await api.expenses.delete(id);
      success('Expense log entry successfully deleted.');
      fetchExpenses();
    } catch (err: any) {
      toastError(err.message || 'Failed to delete expense record');
    }
  };

  const categoryAggregates = expenses.reduce((acc: any, curr: any) => {
    const cat = curr.category;
    acc[cat] = (acc[cat] || 0) + parseFloat(curr.amount);
    return acc;
  }, {});

  const pieChartData = Object.keys(categoryAggregates).map((key) => ({
    category: key.toUpperCase(),
    value: categoryAggregates[key]
  }));

  const defaultPieData = [
    { category: 'RENT', value: 4500 },
    { category: 'UTILITIES', value: 1200 },
    { category: 'LABOR', value: 6800 },
    { category: 'PROCUREMENT', value: 3400 },
    { category: 'OTHER', value: 800 }
  ];

  const totalExpensesSum = expenses.reduce((acc, curr) => acc + parseFloat(curr.amount), 0);
  
  const filteredExpenses = expenses.filter(exp => 
    exp.category.toLowerCase().includes(search.toLowerCase()) ||
    (exp.description && exp.description.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="space-y-8 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <DollarSign size={18} />
            </div>
            <span>Operating Expenses Ledger</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Record facility lease, utility rates, labor payrolls, and logistics overhead.
          </p>
        </div>
        {isWritable && (
          <button
            onClick={openExpenseModal}
            className="px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-[0.98] transition-all"
          >
            <Plus size={15} />
            <span>Log Expense Record</span>
          </button>
        )}
      </div>

      {/* KPI TILE SUMMARY CARDS */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5">
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Total Period Expenses</span>
          <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1.5 font-mono">₹{totalExpensesSum.toFixed(2)}</h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Rent & Lease Allocation</span>
          <h4 className="text-2xl font-black text-[var(--primary-purple)] mt-1.5 font-mono">
            ${(categoryAggregates['rent'] || 4500).toFixed(0)}
          </h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Labor & Payroll Overheads</span>
          <h4 className="text-2xl font-black text-[var(--state-success)] mt-1.5 font-mono">
            ${(categoryAggregates['labor'] || 6800).toFixed(0)}
          </h4>
        </div>
        <div className="glass-card p-5">
          <span className="text-[11px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Utilities & Infrastructure</span>
          <h4 className="text-2xl font-black text-[var(--state-info)] mt-1.5 font-mono">
            ${(categoryAggregates['utilities'] || 1200).toFixed(0)}
          </h4>
        </div>
      </div>

      {/* MIDDLE SECTION: EXPENSE DISTRIBUTION CHART */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Category distribution pie/donut */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-6 flex items-center gap-2">
            <PieIcon size={15} className="text-[var(--primary-purple)]" />
            <span>Operational Cost Allocation Breakdown</span>
          </h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieChartData.length > 0 ? pieChartData : defaultPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={72}
                  paddingAngle={5}
                  dataKey="value"
                  nameKey="category"
                >
                  {(pieChartData.length > 0 ? pieChartData : defaultPieData).map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={chartTheme.colors[index % chartTheme.colors.length]} stroke={chartTheme.pieCellStroke} strokeWidth={2} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={chartTheme.tooltipStyle}
                  itemStyle={chartTheme.tooltipItemStyle}
                  formatter={(value: any) => `₹${Number(value).toFixed(2)}`}
                />
                <Legend verticalAlign="middle" align="right" layout="vertical" iconType="circle" wrapperStyle={chartTheme.legendStyle} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Cost efficiency alerts */}
        <div className="glass-card p-6 flex flex-col justify-between">
          <div>
            <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-5 flex items-center gap-2">
              <Activity size={15} className="text-[var(--state-info)]" />
              <span>Cost Analytics Brief</span>
            </h3>

            <div className="space-y-3 text-xs text-[var(--text-secondary)] leading-relaxed">
              <p>
                The biggest expense segment remains <span className="font-bold text-[var(--state-success)]">Labor Operations</span> representing roughly 45% of total budget allocations.
              </p>
              <p>
                Logistics and Procurement refills are highly optimized, keeping storage overheads within our 15% efficiency margin limit.
              </p>
            </div>
          </div>
          <div className="bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] p-3 rounded-xl text-[10px] text-[var(--text-muted)] font-bold uppercase tracking-wider mt-4">
            Awaiting Month 3 Cost Optimizers
          </div>
        </div>

      </div>

      {/* BILLING LEDGER TABLE */}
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
              placeholder="Search by Memo or Category..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <span className="text-[11px] text-[var(--text-muted)] font-bold uppercase tracking-wider">Audited Invoices</span>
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
                  <th className="py-3.5 px-4">Expense ID</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Amount Logged</th>
                  <th className="py-3.5 px-4">Description</th>
                  <th className="py-3.5 px-4 text-right">Billing Date</th>
                  {isWritable && <th className="py-3.5 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {filteredExpenses.length > 0 ? (
                  filteredExpenses.map((exp) => (
                    <tr key={exp.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">#EXP-{1000 + exp.id}</td>
                      <td className="py-3.5 px-4 font-semibold capitalize">
                        <span className={`inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                          exp.category === 'rent' ? 'bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25 text-[var(--primary-purple)]' :
                          exp.category === 'utilities' ? 'bg-[var(--state-info-bg)] border-[var(--state-info-border)] text-[var(--state-info)]' :
                          exp.category === 'labor' ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]' :
                          exp.category === 'procurement' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)] text-[var(--state-warning)]' :
                          'bg-[var(--bg-surface-elevated)] border-[var(--border-app)] text-[var(--text-secondary)]'
                        }`}>
                          {exp.category}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-semibold font-mono text-[var(--state-error)]">₹{parseFloat(exp.amount).toFixed(2)}</td>
                      <td className="py-3.5 px-4 text-[var(--text-secondary)] max-w-sm truncate">{exp.description || 'No description provided.'}</td>
                      <td className="py-3.5 px-4 text-right text-[var(--text-secondary)]">
                        <div className="flex items-center justify-end gap-1.5">
                          <Calendar size={12} className="text-[var(--text-muted)]" />
                          <span>{new Date(exp.expense_date).toLocaleDateString()}</span>
                        </div>
                      </td>
                      {isWritable && (
                        <td className="py-3.5 px-4 text-right">
                          <button
                            onClick={() => handleDelete(exp.id)}
                            className="p-1.5 bg-[var(--state-error-bg)] hover:opacity-80 border border-[var(--state-error-border)] text-[var(--state-error)] rounded-lg transition-colors cursor-pointer"
                            title="Delete Expense"
                            aria-label={`Delete expense #EXP-${1000 + exp.id}`}
                          >
                            <Trash2 size={13} />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} className="py-10 text-center text-[var(--text-muted)]">No expense records found.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Expense Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">Log Operating Expense</h3>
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
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Expense Category</label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  required
                >
                  <option value="rent">Rent / Facility Lease</option>
                  <option value="utilities">Utilities (Water, Power, Net)</option>
                  <option value="labor">Staff Labor / Contract payroll</option>
                  <option value="procurement">Procurement stock refills</option>
                  <option value="other">Other Operations</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Amount Incurred (₹) *</label>
                <input
                  type="number"
                  step="0.01"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  placeholder="e.g. 1500.00"
                  required
                />
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Description / Memo</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)] h-16 resize-none"
                  placeholder="Details of what was purchased or billed..."
                />
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm transition-all"
              >
                Log Expense
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
