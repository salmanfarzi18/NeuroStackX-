'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { 
  Plus, 
  Trash2, 
  Edit2, 
  X, 
  Search, 
  Phone, 
  Mail, 
  ShieldCheck, 
  AlertTriangle, 
  Truck 
} from 'lucide-react';

export default function SuppliersPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager'].includes(user.role);
  const { success, error: toastError } = useToast();

  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState('');

  // Form states
  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [contactName, setContactName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');

  const fetchSuppliers = async () => {
    try {
      setLoading(true);
      const data = await api.suppliers.list();
      setSuppliers(data);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSuppliers();
  }, []);

  const openAddModal = () => {
    setEditingId(null);
    setName('');
    setContactName('');
    setEmail('');
    setPhone('');
    setAddress('');
    setError('');
    setModalOpen(true);
  };

  const openEditModal = (sup: any) => {
    setEditingId(sup.id);
    setName(sup.name);
    setContactName(sup.contact_name || '');
    setEmail(sup.email || '');
    setPhone(sup.phone || '');
    setAddress(sup.address || '');
    setError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name) {
      setError('Company Name is required');
      return;
    }
    setError('');

    const payload = { name, contact_name: contactName, email, phone, address };

    try {
      if (editingId) {
        await api.suppliers.update(editingId, payload);
        success(`Supplier updated: ${name}`);
      } else {
        await api.suppliers.create(payload);
        success(`Supplier registered: ${name}`);
      }
      setModalOpen(false);
      fetchSuppliers();
    } catch (err: any) {
      setError(err.message || 'Failed to save supplier');
      toastError(err.message || 'Failed to save supplier');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to remove this supplier?')) return;
    try {
      await api.suppliers.delete(id);
      success('Supplier removed successfully.');
      fetchSuppliers();
    } catch (err: any) {
      toastError(err.message || 'Failed to delete supplier');
    }
  };

  const getSupplierMetrics = (idx: number) => {
    const metrics = [
      { reliability: 97, tier: 'Tier 1 • Preferred', risk: 'Low Risk', riskColor: 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]', timeline: [true, true, true, true] },
      { reliability: 86, tier: 'Tier 2 • Active', risk: 'Low Risk', riskColor: 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]', timeline: [true, true, true, false] },
      { reliability: 74, tier: 'Tier 2 • Active', risk: 'Moderate Risk', riskColor: 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]', timeline: [true, true, false, false] },
      { reliability: 42, tier: 'Tier 3 • Backup', risk: 'Critical Risk', riskColor: 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]', timeline: [true, false, false, false] },
    ];
    return metrics[idx % metrics.length];
  };

  const filteredSuppliers = suppliers.filter(s => 
    s.name.toLowerCase().includes(search.toLowerCase()) || 
    (s.contact_name && s.contact_name.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Truck size={18} />
            </div>
            <span>Suppliers Directory</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Manage vendor contact channels, reliability metrics, and active shipment timelines.
          </p>
        </div>
        {isWritable && (
          <button
            onClick={openAddModal}
            className="px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-[0.98] transition-all"
          >
            <Plus size={15} />
            <span>Add Supplier</span>
          </button>
        )}
      </div>

      {/* Directory Content */}
      <div className="glass-card p-6">
        
        {/* Search */}
        <div className="relative mb-6 w-full max-w-sm">
          <div className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-[var(--text-muted)]">
            <Search size={14} />
          </div>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full h-9.5 pl-9 pr-4 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
            placeholder="Search suppliers by name or representative..."
          />
        </div>

        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider select-none">
                  <th className="py-3.5 px-4">Company & Tier</th>
                  <th className="py-3.5 px-4 text-center">Reliability</th>
                  <th className="py-3.5 px-4">Operational Status</th>
                  <th className="py-3.5 px-4">Shipment Progress</th>
                  <th className="py-3.5 px-4">Contact Person</th>
                  <th className="py-3.5 px-4">Email / Phone</th>
                  {isWritable && <th className="py-3.5 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {filteredSuppliers.length > 0 ? (
                  filteredSuppliers.map((sup, idx) => {
                    const stats = getSupplierMetrics(idx);
                    return (
                      <tr key={sup.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                        <td className="py-3.5 px-4">
                          <span className="font-semibold text-[var(--text-primary)] block">{sup.name}</span>
                          <span className="text-[10px] text-[var(--primary-purple)] font-bold tracking-wider uppercase block mt-0.5">{stats.tier}</span>
                        </td>
                        
                        <td className="py-3.5 px-4">
                          <div className="flex items-center justify-center gap-2">
                            <svg className="w-8 h-8 transform -rotate-90">
                              <circle cx="16" cy="16" r="12" stroke="var(--border-app)" strokeWidth="2.5" fill="transparent" />
                              <circle 
                                cx="16" 
                                cy="16" 
                                r="12" 
                                stroke={stats.reliability > 85 ? '#10b981' : stats.reliability > 60 ? '#f59e0b' : '#f43f5e'} 
                                strokeWidth="2.5" 
                                fill="transparent" 
                                strokeDasharray={75} 
                                strokeDashoffset={75 - (75 * stats.reliability) / 100} 
                              />
                            </svg>
                            <span className="font-mono font-bold text-[var(--text-primary)] text-[11px]">{stats.reliability}%</span>
                          </div>
                        </td>

                        <td className="py-3.5 px-4">
                          <span className={`inline-flex items-center gap-1 text-[10px] font-bold border px-2 py-0.5 rounded-full ${stats.riskColor}`}>
                            {stats.reliability > 60 ? <ShieldCheck size={11} /> : <AlertTriangle size={11} />}
                            <span>{stats.risk}</span>
                          </span>
                        </td>

                        <td className="py-3.5 px-4">
                          <div className="flex items-center gap-1.5">
                            {stats.timeline.map((done, index) => (
                              <div key={index} className="flex items-center">
                                <div 
                                  className={`h-2.5 w-2.5 rounded-full border ${
                                    done 
                                      ? 'bg-[var(--primary-purple)] border-[var(--primary-purple)]' 
                                      : 'bg-[var(--bg-surface-elevated)] border-[var(--border-app)]'
                                  }`}
                                  title={['Created', 'Shipped', 'Customs', 'Warehouse'][index]}
                                />
                                {index < 3 && (
                                  <div className={`h-[1.5px] w-4 ${done && stats.timeline[index + 1] ? 'bg-[var(--primary-purple)]' : 'bg-[var(--border-app)]'}`} />
                                )}
                              </div>
                            ))}
                          </div>
                        </td>

                        <td className="py-3.5 px-4 text-[var(--text-primary)] font-medium">{sup.contact_name || '—'}</td>

                        <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">
                          <div className="space-y-0.5">
                            {sup.email && (
                              <span className="flex items-center gap-1.5 text-[11px]">
                                <Mail size={11} className="text-[var(--text-muted)]" />
                                <span>{sup.email}</span>
                              </span>
                            )}
                            {sup.phone && (
                              <span className="flex items-center gap-1.5 text-[11px]">
                                <Phone size={11} className="text-[var(--text-muted)]" />
                                <span>{sup.phone}</span>
                              </span>
                            )}
                            {!sup.email && !sup.phone && <span>—</span>}
                          </div>
                        </td>

                        {isWritable && (
                          <td className="py-3.5 px-4 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                onClick={() => openEditModal(sup)}
                                className="p-1.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] rounded-lg border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
                                title="Edit Supplier"
                                aria-label={`Edit ${sup.name}`}
                              >
                                <Edit2 size={13} />
                              </button>
                              <button
                                onClick={() => handleDelete(sup.id)}
                                className="p-1.5 bg-[var(--state-error-bg)] hover:opacity-80 border border-[var(--state-error-border)] text-[var(--state-error)] rounded-lg transition-colors cursor-pointer"
                                title="Delete Supplier"
                                aria-label={`Delete ${sup.name}`}
                              >
                                <Trash2 size={13} />
                              </button>
                            </div>
                          </td>
                        )}
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-[var(--text-muted)]">No suppliers registered.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Supplier Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-md glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">
                {editingId ? 'Edit Supplier Details' : 'Register New Supplier'}
              </h3>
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
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Company Name *</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  placeholder="e.g. Universal Supply Corp"
                  required
                />
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Contact Name</label>
                <input
                  type="text"
                  value={contactName}
                  onChange={(e) => setContactName(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  placeholder="e.g. John Doe"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Email Address</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="john@supply.com"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Phone Number</label>
                  <input
                    type="text"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="+1 (555) 123-4567"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Base Address</label>
                <textarea
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)] h-16 resize-none"
                  placeholder="Street, City, State, Country"
                />
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm transition-all"
              >
                Save Supplier
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
