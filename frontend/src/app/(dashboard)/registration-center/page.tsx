'use client';

import React, { useState, useEffect } from 'react';
import { useAuthStore } from '../../../store/auth';
import { api } from '../../../lib/api';
import { useToast } from '../../../components/ui/toast';
import { 
  Barcode, Package, Calendar, AlertTriangle, 
  CheckCircle, Clock, Search, Plus, Save
} from 'lucide-react';

export default function RegistrationCenter() {
  const { user } = useAuthStore();
  const { toast } = useToast();
  
  const [stats, setStats] = useState({
    total_batches: 0,
    active_batches: 0,
    expiring_soon: 0,
    critical_batches: 0
  });
  
  const [batches, setBatches] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  
  const [loading, setLoading] = useState(true);
  const [barcodeInput, setBarcodeInput] = useState('');
  
  const [formData, setFormData] = useState({
    product_id: '',
    supplier_id: '',
    barcode: '',
    batch_number: '',
    quantity: '',
    manufacturing_date: '',
    expiry_date: ''
  });

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, batchesRes, productsRes, suppliersRes] = await Promise.all([
        api.registration.getStats(),
        api.registration.getAllBatches(),
        api.products.list(),
        api.suppliers.list()
      ]);
      setStats(statsRes);
      setBatches(batchesRes);
      setProducts(productsRes);
      setSuppliers(suppliersRes);
    } catch (error: any) {
      console.warn(error.message || error);
      toast("Failed to fetch registration data", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleBarcodeLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!barcodeInput) return;
    
    try {
      const result = await api.registration.lookupBarcode(barcodeInput);
      const matchProduct = products.find(p => p.name.toLowerCase() === result.product.toLowerCase());
      
      setFormData({
        ...formData,
        barcode: result.barcode,
        product_id: matchProduct ? matchProduct.id.toString() : ''
      });
      toast(`Found product: ${result.product}`, "success");
    } catch (error) {
      toast("Barcode not found in catalog", "error");
    }
  };

  const handleRegisterBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        product_id: parseInt(formData.product_id),
        supplier_id: parseInt(formData.supplier_id),
        barcode: formData.barcode,
        batch_number: formData.batch_number,
        quantity: parseInt(formData.quantity),
        manufacturing_date: new Date(formData.manufacturing_date).toISOString(),
        expiry_date: new Date(formData.expiry_date).toISOString()
      };
      
      await api.registration.registerBatch(payload);
      toast("Batch successfully registered!", "success");
      
      setFormData({
        product_id: '',
        supplier_id: '',
        barcode: '',
        batch_number: '',
        quantity: '',
        manufacturing_date: '',
        expiry_date: ''
      });
      
      fetchData();
    } catch (error: any) {
      toast(error.message || "Failed to register batch", "error");
    }
  };
  
  const canEdit = user?.role === 'admin' || user?.role === 'manager';

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      <div className="bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
            <Barcode size={18} />
          </div>
          <span>Smart Product Registration Center</span>
        </h2>
        <p className="text-xs text-[var(--text-secondary)] mt-1">
          Automate warehouse product onboarding and batch lifecycle tracking
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-4 flex flex-col justify-center">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)] rounded-xl">
              <Package size={18} />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Total Batches</h3>
          </div>
          <p className="text-2xl font-black text-[var(--text-primary)] font-mono pl-11">{stats.total_batches}</p>
        </div>
        <div className="glass-card p-4 flex flex-col justify-center">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] rounded-xl">
              <CheckCircle size={18} />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Active Batches</h3>
          </div>
          <p className="text-2xl font-black text-[var(--text-primary)] font-mono pl-11">{stats.active_batches}</p>
        </div>
        <div className="glass-card p-4 flex flex-col justify-center">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-[var(--state-warning-bg)] text-[var(--state-warning)] border border-[var(--state-warning-border)] rounded-xl">
              <Clock size={18} />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Expiring Soon</h3>
          </div>
          <p className="text-2xl font-black text-[var(--text-primary)] font-mono pl-11">{stats.expiring_soon}</p>
        </div>
        <div className="glass-card p-4 flex flex-col justify-center">
          <div className="flex items-center gap-3 mb-2">
            <div className="p-2 bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] rounded-xl">
              <AlertTriangle size={18} />
            </div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">Critical Batches</h3>
          </div>
          <p className="text-2xl font-black text-[var(--text-primary)] font-mono pl-11">{stats.critical_batches}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Form & Scanner */}
        {canEdit && (
          <div className="lg:col-span-1 space-y-6">
            
            {/* Barcode Scanner Panel */}
            <div className="glass-card overflow-hidden">
              <div className="px-5 py-4 border-b border-[var(--border-subtle)] flex justify-between items-center">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
                  <Barcode size={16} className="text-[var(--primary-purple)]" />
                  <span>Barcode Scanner</span>
                </h3>
              </div>
              <div className="p-5">
                <form onSubmit={handleBarcodeLookup} className="flex gap-2">
                  <input
                    type="text"
                    value={barcodeInput}
                    onChange={(e) => setBarcodeInput(e.target.value)}
                    placeholder="Scan or enter barcode..."
                    className="flex-1 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3.5 py-2 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] transition-colors"
                  />
                  <button type="submit" className="bg-[var(--btn-primary)] hover:opacity-90 text-white p-2 rounded-xl transition-colors cursor-pointer" aria-label="Lookup Barcode">
                    <Search size={18} />
                  </button>
                </form>
              </div>
            </div>

            {/* Batch Registration Form */}
            <div className="glass-card overflow-hidden">
              <div className="px-5 py-4 border-b border-[var(--border-subtle)]">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
                  <Plus size={16} className="text-[var(--primary-purple)]" />
                  <span>Register New Batch</span>
                </h3>
              </div>
              <div className="p-5">
                <form onSubmit={handleRegisterBatch} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="col-span-2">
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Barcode</label>
                      <input 
                        type="text" 
                        required
                        value={formData.barcode}
                        onChange={(e) => setFormData({...formData, barcode: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]" 
                      />
                    </div>
                    
                    <div className="col-span-2">
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Product</label>
                      <select 
                        required
                        value={formData.product_id}
                        onChange={(e) => setFormData({...formData, product_id: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                      >
                        <option value="">Select Product...</option>
                        {products.map((p: any) => (
                          <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                        ))}
                      </select>
                    </div>

                    <div className="col-span-2">
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Supplier</label>
                      <select 
                        required
                        value={formData.supplier_id}
                        onChange={(e) => setFormData({...formData, supplier_id: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                      >
                        <option value="">Select Supplier...</option>
                        {suppliers.map((s: any) => (
                          <option key={s.id} value={s.id}>{s.name}</option>
                        ))}
                      </select>
                    </div>

                    <div className="col-span-2">
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Batch Number</label>
                      <input 
                        type="text" 
                        required
                        value={formData.batch_number}
                        onChange={(e) => setFormData({...formData, batch_number: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]" 
                      />
                    </div>

                    <div className="col-span-2">
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Quantity Received</label>
                      <input 
                        type="number" 
                        required min="1"
                        value={formData.quantity}
                        onChange={(e) => setFormData({...formData, quantity: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]" 
                      />
                    </div>

                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Manufacturing Date</label>
                      <input 
                        type="date" 
                        required
                        value={formData.manufacturing_date}
                        onChange={(e) => setFormData({...formData, manufacturing_date: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]" 
                      />
                    </div>

                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wide text-[var(--text-secondary)] mb-1">Expiry Date</label>
                      <input 
                        type="date" 
                        required
                        value={formData.expiry_date}
                        onChange={(e) => setFormData({...formData, expiry_date: e.target.value})}
                        className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]" 
                      />
                    </div>
                  </div>

                  <button 
                    type="submit" 
                    className="w-full mt-2 bg-[var(--btn-primary)] hover:opacity-90 text-white font-bold text-xs py-2.5 rounded-xl flex items-center justify-center gap-2 transition-colors cursor-pointer"
                  >
                    <Save size={16} />
                    Register Batch
                  </button>
                </form>
              </div>
            </div>
          </div>
        )}

        {/* Right Column: Batch History */}
        <div className={`glass-card overflow-hidden flex flex-col ${canEdit ? 'lg:col-span-2' : 'lg:col-span-3'}`}>
          <div className="px-5 py-4 border-b border-[var(--border-subtle)] flex justify-between items-center">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-primary)] flex items-center gap-2">
              <Calendar size={16} className="text-[var(--primary-purple)]" />
              <span>Batch History</span>
            </h3>
          </div>
          
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs whitespace-nowrap border-collapse">
              <thead className="bg-[var(--bg-table-header)] text-[var(--text-secondary)] uppercase text-[11px] tracking-wider border-b border-[var(--border-app)]">
                <tr>
                  <th className="px-5 py-3.5 font-bold">Batch No.</th>
                  <th className="px-5 py-3.5 font-bold">Product</th>
                  <th className="px-5 py-3.5 font-bold">Qty (Rem/Total)</th>
                  <th className="px-5 py-3.5 font-bold">Expiry</th>
                  <th className="px-5 py-3.5 font-bold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {batches.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-5 py-10 text-center text-[var(--text-muted)]">No batches registered yet.</td>
                  </tr>
                ) : batches.map((batch: any) => {
                  const product = products.find((p: any) => p.id === batch.product_id);
                  return (
                    <tr key={batch.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="px-5 py-3.5">
                        <div className="font-semibold text-[var(--text-primary)] font-mono">{batch.batch_number}</div>
                        <div className="text-[11px] text-[var(--text-muted)] font-mono">BC: {batch.barcode}</div>
                      </td>
                      <td className="px-5 py-3.5 font-medium text-[var(--text-primary)]">
                        {product ? product.name : `ID: ${batch.product_id}`}
                      </td>
                      <td className="px-5 py-3.5 font-mono">
                        <span className="font-semibold text-[var(--text-primary)]">{batch.remaining_quantity}</span>
                        <span className="text-[var(--text-muted)]"> / {batch.quantity}</span>
                      </td>
                      <td className="px-5 py-3.5 text-[var(--text-secondary)] font-mono">
                        {new Date(batch.expiry_date).toLocaleDateString()}
                      </td>
                      <td className="px-5 py-3.5">
                        {batch.status === 'ACTIVE' && <span className="px-2.5 py-0.5 bg-[var(--state-success-bg)] text-[var(--state-success)] text-[11px] font-bold rounded-full border border-[var(--state-success-border)]">Active</span>}
                        {batch.status === 'EXPIRING_SOON' && <span className="px-2.5 py-0.5 bg-[var(--state-warning-bg)] text-[var(--state-warning)] text-[11px] font-bold rounded-full border border-[var(--state-warning-border)]">Expiring Soon</span>}
                        {batch.status === 'CRITICAL' && <span className="px-2.5 py-0.5 bg-[var(--state-error-bg)] text-[var(--state-error)] text-[11px] font-bold rounded-full border border-[var(--state-error-border)]">Critical</span>}
                        {batch.status === 'EXPIRED' && <span className="px-2.5 py-0.5 bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] text-[11px] font-bold rounded-full border border-[var(--border-app)]">Expired</span>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
        
      </div>
    </div>
  );
}
