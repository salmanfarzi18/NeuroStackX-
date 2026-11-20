'use client';

import { useState, useEffect } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { Plus, Trash2, Edit2, X, ShieldAlert, Key, Users } from 'lucide-react';

export default function UsersPage() {
  const currentUser = useAuthStore((state) => state.user);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState('');

  // Form states
  const [editingId, setEditingId] = useState<number | null>(null);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('staff');

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const data = await api.users.list();
      setUsers(data);
    } catch (e: any) {
      console.warn(e.message || e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (currentUser?.role === 'admin') {
      fetchUsers();
    }
  }, [currentUser]);

  if (currentUser?.role !== 'admin') {
    return (
      <div className="flex flex-col items-center justify-center h-[50vh] text-center max-w-md mx-auto">
        <ShieldAlert size={48} className="text-[var(--state-error)] mb-4" />
        <h3 className="text-base font-bold text-[var(--text-primary)] uppercase tracking-wider">Access Restricted</h3>
        <p className="text-xs text-[var(--text-secondary)] mt-2">
          Only accounts with Admin permissions are authorized to view user directory logs.
        </p>
      </div>
    );
  }

  const openAddModal = () => {
    setEditingId(null);
    setUsername('');
    setEmail('');
    setPassword('');
    setRole('staff');
    setError('');
    setModalOpen(true);
  };

  const openEditModal = (userItem: any) => {
    setEditingId(userItem.id);
    setUsername(userItem.username);
    setEmail(userItem.email);
    setPassword('');
    setRole(userItem.role);
    setError('');
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !email || (!editingId && !password)) {
      setError('Please fill in all required fields');
      return;
    }
    setError('');

    const payload: any = { username, email, role };
    if (password) payload.password = password;

    try {
      if (editingId) {
        await api.users.update(editingId, payload);
      } else {
        await api.users.create(payload);
      }
      setModalOpen(false);
      fetchUsers();
    } catch (err: any) {
      setError(err.message || 'Failed to save user profile');
    }
  };

  const handleDelete = async (id: number) => {
    if (id === currentUser.id) {
      alert('You cannot delete your own admin account.');
      return;
    }
    if (!confirm('Are you sure you want to remove this user from the system?')) return;
    try {
      await api.users.delete(id);
      fetchUsers();
    } catch (err: any) {
      alert(err.message || 'Failed to remove user account');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Users size={18} />
            </div>
            <span>System Users & Access Control</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Manage personnel database credentials, system roles, and write privileges.
          </p>
        </div>
        <button
          onClick={openAddModal}
          className="px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold flex items-center gap-2 cursor-pointer shadow-sm active:scale-[0.98] transition-all"
        >
          <Plus size={15} />
          <span>Register New User</span>
        </button>
      </div>

      {/* Directory Table */}
      <div className="glass-card p-6">
        {loading ? (
          <div className="flex h-40 items-center justify-center">
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-purple)] border-t-transparent"></div>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">User Details</th>
                  <th className="py-3.5 px-4">Email</th>
                  <th className="py-3.5 px-4">Security Role</th>
                  <th className="py-3.5 px-4 text-right">Registration Date</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {users.map((item) => (
                  <tr key={item.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="py-3.5 px-4 font-semibold text-[var(--text-primary)] capitalize">{item.username}</td>
                    <td className="py-3.5 px-4 font-mono text-[var(--text-secondary)]">{item.email}</td>
                    <td className="py-3.5 px-4">
                      <span className={`inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider border ${
                        item.role === 'admin' ? 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]' :
                        item.role === 'manager' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)] text-[var(--state-warning)]' :
                        'bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25 text-[var(--primary-purple)]'
                      }`}>
                        {item.role}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right text-[var(--text-secondary)]">{new Date(item.created_at).toLocaleDateString()}</td>
                    <td className="py-3.5 px-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          onClick={() => openEditModal(item)}
                          className="p-1.5 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] rounded-lg border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
                          title="Edit profile"
                          aria-label={`Edit ${item.username}`}
                        >
                          <Edit2 size={13} />
                        </button>
                        <button
                          onClick={() => handleDelete(item.id)}
                          disabled={item.id === currentUser.id}
                          className="p-1.5 bg-[var(--state-error-bg)] hover:opacity-80 border border-[var(--state-error-border)] text-[var(--state-error)] rounded-lg transition-colors disabled:opacity-40 cursor-pointer"
                          title="Delete profile"
                          aria-label={`Delete ${item.username}`}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* User Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
          <div className="w-full max-w-sm glass-card p-6 bg-[var(--bg-modal)] border border-[var(--border-app)] rounded-2xl shadow-2xl animate-fade-in">
            <div className="flex justify-between items-center pb-4 border-b border-[var(--border-app)] mb-6">
              <h3 className="text-sm font-bold text-[var(--text-primary)] uppercase tracking-wider">
                {editingId ? 'Edit Personnel Access' : 'Register System User'}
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
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Username *</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  placeholder="e.g. janesmith"
                  required
                />
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Email Address *</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  placeholder="jane@warehouse.com"
                  required
                />
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">
                  Password {editingId && '(Leave blank to keep current)'} *
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--text-muted)]">
                    <Key size={13} />
                  </div>
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                    placeholder="••••••••"
                    required={!editingId}
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wide mb-1.5">Security Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full px-3 py-2 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
                  required
                >
                  <option value="admin">System Admin (Full rights)</option>
                  <option value="manager">Manager (Approve actions, edit catalog)</option>
                  <option value="staff">Staff (Log transactions and edits)</option>
                </select>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer shadow-sm transition-all"
              >
                Save User Profile
              </button>
            </form>
          </div>
        </div>
      )}

    </div>
  );
}
