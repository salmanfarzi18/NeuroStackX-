'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { 
  Plus, 
  Search, 
  Edit2, 
  Trash2, 
  X, 
  ChevronsUpDown, 
  ShoppingBag
} from 'lucide-react';

export default function ProductsPage() {
  const user = useAuthStore((state) => state.user);
  const isWritable = user && ['admin', 'manager'].includes(user.role);
  const { success, error: toastError, info } = useToast();

  const [products, setProducts] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);

  // Sorting & Filtering
  const [activeCategory, setActiveCategory] = useState<string>('all');
  const [sortColumn, setSortColumn] = useState<'name' | 'sku' | 'price' | 'category'>('name');
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc');
  
  // Bulk selection states
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  // Form states
  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [sku, setSku] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('');
  const [price, setPrice] = useState('');
  const [supplierId, setSupplierId] = useState('');
  const [initialStock, setInitialStock] = useState('0');
  const [reorderPoint, setReorderPoint] = useState('10');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [prodsData, supsData] = await Promise.all([
        api.products.list(),
        api.suppliers.list()
      ]);
      setProducts(prodsData);
      setSuppliers(supsData);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const openAddModal = () => {
    setEditingId(null);
    setName('');
    setSku('');
    setDescription('');
    setCategory('');
    setPrice('');
    setSupplierId(suppliers[0]?.id || '');
    setInitialStock('0');
    setReorderPoint('10');
    setError('');
    setModalOpen(true);
  };

  const openEditModal = (prod: any) => {
    setEditingId(prod.id);
    setName(prod.name);
    setSku(prod.sku);
    setDescription(prod.description || '');
    setCategory(prod.category);
    setPrice(prod.price);
    setSupplierId(prod.supplier_id || '');
    setError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !sku || !category || !price) {
      setError('Required fields are missing');
      return;
    }
    setError('');

    const payload = {
      name,
      sku,
      description,
      category,
      price: parseFloat(price),
      supplier_id: supplierId ? parseInt(supplierId) : null,
      initial_stock: parseInt(initialStock),
      reorder_point: parseInt(reorderPoint)
    };

    try {
      if (editingId) {
        await api.products.update(editingId, payload);
        success(`Product updated successfully: ${name}`);
      } else {
        await api.products.create(payload);
        success(`New product SKU added: ${name}`);
      }
      setModalOpen(false);
      fetchData();
    } catch (err: any) {
      setError(err.message || 'Failed to save product');
      toastError(err.message || 'Failed to save product');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this product?')) return;
    try {
      await api.products.delete(id);
      success('Product SKU successfully deleted.');
      setSelectedIds(prev => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
      fetchData();
    } catch (err: any) {
      toastError(err.message || 'Failed to delete product');
    }
  };

  // Bulk deletion
  const handleBulkDelete = async () => {
    if (!isWritable) return;
    if (selectedIds.size === 0) return;
    if (!confirm(`Are you sure you want to delete ${selectedIds.size} selected products?`)) return;
    
    info(`Bulk deleting ${selectedIds.size} SKUs...`);
    try {
      await Promise.all(Array.from(selectedIds).map(id => api.products.delete(id)));
      success(`Successfully deleted ${selectedIds.size} products.`);
      setSelectedIds(new Set());
      fetchData();
    } catch (e: any) {
      toastError('Some products could not be deleted.');
      fetchData();
    }
  };

  // Bulk categorization
  const handleBulkRecategorize = async () => {
    if (!isWritable || selectedIds.size === 0) return;
    const newCat = prompt('Enter new category for selected products:');
    if (!newCat) return;

    info(`Bulk updating categories for ${selectedIds.size} SKUs...`);
    try {
      await Promise.all(Array.from(selectedIds).map(async (id) => {
        const p = products.find(prod => prod.id === id);
        if (p) {
          await api.products.update(id, {
            name: p.name,
            sku: p.sku,
            category: newCat,
            price: parseFloat(p.price)
          });
        }
      }));
      success(`Successfully categorized ${selectedIds.size} products to: ${newCat}`);
      setSelectedIds(new Set());
      fetchData();
    } catch (e: any) {
      toastError('Failed to categorize products.');
    }
  };

  // Toggle selection
  const toggleSelect = (id: number) => {
    setSelectedIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  // Sorting handler
  const handleSort = (column: typeof sortColumn) => {
    if (sortColumn === column) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortColumn(column);
      setSortDirection('asc');
    }
  };

  // Unique Categories extraction
  const categories = ['all', ...Array.from(new Set(products.map(p => p.category?.toLowerCase()).filter(Boolean)))];

  // Filtering
  const filteredProducts = products.filter(p => {
    const matchesSearch = p.name.toLowerCase().includes(search.toLowerCase()) || 
                          p.sku.toLowerCase().includes(search.toLowerCase()) ||
                          p.category.toLowerCase().includes(search.toLowerCase());
    
    const matchesCategory = activeCategory === 'all' || p.category?.toLowerCase() === activeCategory;
    
    return matchesSearch && matchesCategory;
  });

  // Sorting
  const sortedProducts = [...filteredProducts].sort((a, b) => {
    let valA = a[sortColumn];
    let valB = b[sortColumn];

    if (sortColumn === 'price') {
      valA = parseFloat(valA);
      valB = parseFloat(valB);
    } else {
      valA = (valA || '').toString().toLowerCase();
      valB = (valB || '').toString().toLowerCase();
    }

    if (valA < valB) return sortDirection === 'asc' ? -1 : 1;
    if (valA > valB) return sortDirection === 'asc' ? 1 : -1;
    return 0;
  });

  // Master checkbox toggle
  const toggleSelectAll = () => {
    if (selectedIds.size === sortedProducts.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(sortedProducts.map(p => p.id)));
    }
  };

  // Category icons
  const getProductAvatar = (catName: string) => {
    const name = catName?.toLowerCase() || '';
    if (name.includes('bever')) return '🥤';
    if (name.includes('groc') || name.includes('food')) return '🌾';
    if (name.includes('snack') || name.includes('sweet')) return '🍪';
    if (name.includes('oil')) return '🫒';
    return '📦';
  };

  return (
    <div className="space-y-6 pb-12">
      
      {/* Header section */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <ShoppingBag size={18} />
            </div>
            <span>Products Directory</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Manage physical warehouse SKUs, price segments, and supplier links.
          </p>
        </div>
        {isWritable && (
          <button
            onClick={openAddModal}
            className="px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-[0.98] transition-all"
          >
            <Plus size={15} />
            <span>Add Product SKU</span>
          </button>
        )}
      </div>

      {/* Category Pills Slider */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 w-full">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => setActiveCategory(cat)}
            className={`px-3.5 py-1.5 rounded-xl text-[11px] font-bold uppercase tracking-wider transition-all border cursor-pointer whitespace-nowrap ${
              activeCategory === cat 
                ? 'bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)] text-[var(--primary-purple)] shadow-2xs' 
                : 'bg-[var(--bg-card)] border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            {cat === 'all' ? 'All Segments' : cat}
          </button>
        ))}
      </div>

      {/* Filter and Table Container */}
      <div className="glass-card p-6">
        
        {/* Table Toolbar */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          
          {/* Search filter */}
          <div className="relative w-full max-w-sm">
            <div className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-[var(--text-muted)]">
              <Search size={14} />
            </div>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full h-9.5 pl-9 pr-4 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] focus:ring-2 focus:ring-[var(--border-focus)]/20 transition-all"
              placeholder="Search products by SKU, name, or category..."
              aria-label="Search products"
            />
          </div>

          {/* Bulk actions panel (conditionally rendered) */}
          {selectedIds.size > 0 && isWritable && (
            <div className="flex items-center gap-2.5 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 px-3.5 py-1.5 rounded-xl animate-fade-in">
              <span className="text-[11px] text-[var(--primary-purple)] font-bold uppercase tracking-wider">{selectedIds.size} Selected</span>
              <div className="h-3.5 w-px bg-[var(--border-app)] mx-0.5"></div>
              <button
                onClick={handleBulkRecategorize}
                className="text-[11px] text-[var(--text-primary)] hover:text-[var(--primary-purple)] font-bold cursor-pointer hover:underline uppercase"
              >
                Categorize
              </button>
              <span className="text-xs text-[var(--text-muted)]">•</span>
              <button
                onClick={handleBulkDelete}
                className="text-[11px] text-[var(--state-error)] hover:underline font-bold cursor-pointer uppercase"
              >
                Delete
              </button>
            </div>
          )}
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
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider select-none">
                  {isWritable && (
                    <th className="py-3.5 pl-4 pr-3 w-10">
                      <input
                        type="checkbox"
                        checked={sortedProducts.length > 0 && selectedIds.size === sortedProducts.length}
                        onChange={toggleSelectAll}
                        aria-label="Select all products"
                        className="rounded border-[var(--border-app)] accent-[var(--primary-purple)] cursor-pointer w-3.5 h-3.5"
                      />
                    </th>
                  )}
                  <th onClick={() => handleSort('name')} className="py-3.5 px-4 cursor-pointer hover:text-[var(--text-primary)] transition-colors">
                    <span className="flex items-center gap-1.5">
                      <span>Product Name</span>
                      <ChevronsUpDown size={12} className="text-[var(--text-muted)]" />
                    </span>
                  </th>
                  <th onClick={() => handleSort('sku')} className="py-3.5 px-4 cursor-pointer hover:text-[var(--text-primary)] transition-colors">
                    <span className="flex items-center gap-1.5">
                      <span>SKU</span>
                      <ChevronsUpDown size={12} className="text-[var(--text-muted)]" />
                    </span>
                  </th>
                  <th onClick={() => handleSort('category')} className="py-3.5 px-4 cursor-pointer hover:text-[var(--text-primary)] transition-colors">
                    <span className="flex items-center gap-1.5">
                      <span>Category</span>
                      <ChevronsUpDown size={12} className="text-[var(--text-muted)]" />
                    </span>
                  </th>
                  <th onClick={() => handleSort('price')} className="py-3.5 px-4 cursor-pointer hover:text-[var(--text-primary)] transition-colors text-right">
                    <span className="flex items-center gap-1.5 justify-end">
                      <span>Unit Price</span>
                      <ChevronsUpDown size={12} className="text-[var(--text-muted)]" />
                    </span>
                  </th>
                  <th className="py-3.5 px-4">Supplier</th>
                  {isWritable && <th className="py-3.5 pl-4 pr-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {sortedProducts.length > 0 ? (
                  sortedProducts.map((prod) => {
                    const isSelected = selectedIds.has(prod.id);
                    return (
                      <tr 
                        key={prod.id} 
                        className={`hover:bg-[var(--bg-table-row-hover)] transition-colors ${isSelected ? 'bg-[var(--primary-purple-subtle)]' : ''}`}
                      >
                        {isWritable && (
                          <td className="py-3.5 pl-4 pr-3">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() => toggleSelect(prod.id)}
                              aria-label={`Select ${prod.name}`}
                              className="rounded border-[var(--border-app)] accent-[var(--primary-purple)] cursor-pointer w-3.5 h-3.5"
                            />
                          </td>
                        )}
                        <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)]">
                          <div className="flex items-center gap-3">
                            <span className="text-base select-none shrink-0">{getProductAvatar(prod.category)}</span>
                            <span className="truncate">{prod.name}</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">{prod.sku}</td>
                        <td className="py-3.5 px-4 capitalize">
                          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] px-2.5 py-0.5 rounded-lg">
                            {prod.category}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 font-mono text-right text-[var(--text-primary)] font-semibold">
                          ${parseFloat(prod.price).toFixed(2)}
                        </td>
                        <td className="py-3.5 px-4 text-[var(--text-secondary)] truncate max-w-[160px]">
                          {prod.supplier?.name || 'No Supplier Linked'}
                        </td>
                        {isWritable && (
                          <td className="py-3.5 pl-4 pr-4 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                onClick={() => openEditModal(prod)}
                                className="p-1.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] rounded-lg border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
                                title="Edit Product"
                                aria-label={`Edit ${prod.name}`}
                              >
                                <Edit2 size={13} />
                              </button>
                              <button
                                onClick={() => handleDelete(prod.id)}
                                className="p-1.5 bg-[var(--state-error-bg)] hover:opacity-80 border border-[var(--state-error-border)] text-[var(--state-error)] rounded-lg transition-colors cursor-pointer"
                                title="Delete Product"
                                aria-label={`Delete ${prod.name}`}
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
                    <td colSpan={isWritable ? 7 : 6} className="py-10 text-center text-[var(--text-muted)]">
                      No products found matching your filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal Dialog */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-lg glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl max-h-[90vh] overflow-y-auto shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">
                {editingId ? 'Edit Product SKU' : 'Register New Product SKU'}
              </h3>
              <button
                onClick={() => setModalOpen(false)}
                aria-label="Close modal"
                className="p-1 rounded-lg text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] cursor-pointer transition-colors"
              >
                <X size={16} />
              </button>
            </div>

            {error && (
              <div className="mb-4 rounded-xl bg-[var(--state-error-bg)] border border-[var(--state-error-border)] p-3 text-xs text-[var(--state-error)] font-medium">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                    Product Name *
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="e.g. Rice Bag"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                    Product SKU *
                  </label>
                  <input
                    type="text"
                    value={sku}
                    onChange={(e) => setSku(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] font-mono placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="e.g. FOOD-RIC-10"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                  Description
                </label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] h-20 resize-none"
                  placeholder="Describe the product physical specs, weight, packaging etc..."
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                    Category *
                  </label>
                  <input
                    type="text"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="e.g. Beverages, Snacks"
                    required
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                    Price ($) *
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={price}
                    onChange={(e) => setPrice(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="e.g. 24.99"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                  Linked Supplier
                </label>
                <select
                  value={supplierId}
                  onChange={(e) => setSupplierId(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                >
                  <option value="">No Supplier</option>
                  {suppliers.map(sup => (
                    <option key={sup.id} value={sup.id}>{sup.name}</option>
                  ))}
                </select>
              </div>

              {!editingId && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-t border-[var(--border-subtle)] pt-4">
                  <div>
                    <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                      Initial Stock Quantity
                    </label>
                    <input
                      type="number"
                      value={initialStock}
                      onChange={(e) => setInitialStock(e.target.value)}
                      className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                      Reorder Threshold Point
                    </label>
                    <input
                      type="number"
                      value={reorderPoint}
                      onChange={(e) => setReorderPoint(e.target.value)}
                      className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    />
                  </div>
                </div>
              )}

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm active:scale-[0.98] transition-all flex items-center justify-center mt-2"
              >
                {editingId ? 'Apply Changes' : 'Register Product'}
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
