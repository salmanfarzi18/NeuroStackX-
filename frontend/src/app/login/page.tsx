'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '../../lib/api';
import { useAuthStore } from '../../store/auth';
import { ThemeSwitcher } from '../../components/ui/theme-switcher';
import { Eye, EyeOff, Lock, User, Bot, ArrowRight, ShieldCheck } from 'lucide-react';

export default function Login() {
  const router = useRouter();
  const token = useAuthStore((state) => state.token);
  const user = useAuthStore((state) => state.user);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // If already logged in, redirect to dashboard
  useEffect(() => {
    if (token && user && user.username) {
      router.push('/dashboard');
    }
  }, [token, user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !password) {
      setError('Please fill in all fields');
      return;
    }

    setLoading(true);
    setError('');

    try {
      await api.auth.login(username, password);
      router.push('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Incorrect username/email or password');
    } finally {
      setLoading(false);
    }
  };

  const fillCredentials = (u: string, p: string) => {
    setUsername(u);
    setPassword(p);
  };

  return (
    <div className="relative flex min-h-screen w-screen items-center justify-center bg-[var(--bg-app)] p-4 overflow-hidden text-[var(--text-primary)]">
      {/* Top Right Theme Switcher */}
      <div className="absolute top-6 right-6 z-20">
        <ThemeSwitcher />
      </div>

      {/* Soft Ambient Depth Background Highlights */}
      <div className="absolute top-1/4 left-1/4 h-[380px] w-[380px] rounded-full bg-violet-500/10 blur-[120px] pointer-events-none"></div>
      <div className="absolute bottom-1/4 right-1/4 h-[380px] w-[380px] rounded-full bg-blue-500/10 blur-[120px] pointer-events-none"></div>

      <div className="w-full max-w-md animate-fade-in relative z-10">
        {/* Brand Header */}
        <div className="mb-8 text-center">
          <div className="inline-flex h-13 w-13 items-center justify-center rounded-2xl bg-gradient-to-tr from-[#7652E8] to-[#4F8CFF] text-white mb-3.5 shadow-md shadow-violet-500/20">
            <Bot size={28} />
          </div>
          <h1 className="text-2xl font-black tracking-tight text-[var(--text-primary)] sm:text-3xl">
            NeuroStack<span className="text-[var(--primary-purple)]">X</span>
          </h1>
          <p className="mt-1.5 text-xs font-medium text-[var(--text-secondary)]">
            AI-Powered Warehouse Intelligence & Digital Twin Platform
          </p>
        </div>

        {/* Adaptive Glass Login Card */}
        <div className="glass-card p-8 border border-[var(--border-app)] bg-[var(--bg-card)] backdrop-blur-xl rounded-3xl shadow-xl">
          <div className="flex items-center justify-between mb-6 pb-4 border-b border-[var(--border-subtle)]">
            <div>
              <h2 className="text-base font-bold text-[var(--text-primary)]">Sign In to Cockpit</h2>
              <span className="text-xs text-[var(--text-secondary)]">Enter your credentials to continue</span>
            </div>
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 shadow-2xs">
              <ShieldCheck size={18} />
            </div>
          </div>
          
          {error && (
            <div className="mb-5 rounded-xl bg-[var(--state-error-bg)] border border-[var(--state-error-border)] p-3.5 text-xs text-[var(--state-error)] font-medium leading-relaxed">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4.5">
            <div>
              <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-2">
                Username or Email
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-[var(--text-muted)]">
                  <User size={16} />
                </div>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] focus:ring-2 focus:ring-[var(--border-focus)]/20 transition-all shadow-2xs"
                  placeholder="e.g. admin or admin@warehouse.com"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-2">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-[var(--text-muted)]">
                  <Lock size={16} />
                </div>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-11 py-2.5 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] focus:ring-2 focus:ring-[var(--border-focus)]/20 transition-all shadow-2xs"
                  placeholder="••••••••"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute inset-y-0 right-0 flex items-center pr-3.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] active:scale-[0.99] text-white rounded-xl text-xs font-bold tracking-wide shadow-md shadow-violet-500/20 transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 mt-2"
            >
              {loading ? (
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white"></div>
              ) : (
                <>
                  <span>Access Warehouse Cockpit</span>
                  <ArrowRight size={14} />
                </>
              )}
            </button>
          </form>
        </div>

        {/* Demo Test Credentials Picker */}
        <div className="mt-5 glass-card p-4.5 border border-[var(--border-app)] bg-[var(--bg-card)] rounded-2xl shadow-xs">
          <div className="flex items-center justify-between mb-2.5">
            <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider">
              Quick Fill Demo Credentials
            </span>
            <span className="text-[10px] font-semibold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] px-2 py-0.5 rounded-full">
              Click to populate
            </span>
          </div>
          <div className="grid grid-cols-3 gap-2 text-xs">
            <button
              type="button"
              onClick={() => fillCredentials('admin', 'AdminPass123')}
              className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 text-left transition-all cursor-pointer shadow-2xs group"
            >
              <span className="font-bold text-[var(--text-primary)] group-hover:text-[var(--primary-purple)] block text-xs">Admin</span>
              <span className="text-[10px] text-[var(--text-secondary)] block">admin</span>
              <span className="text-[9px] text-[var(--text-muted)] block font-mono mt-0.5">AdminPass123</span>
            </button>
            <button
              type="button"
              onClick={() => fillCredentials('manager', 'ManagerPass123')}
              className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 text-left transition-all cursor-pointer shadow-2xs group"
            >
              <span className="font-bold text-[var(--text-primary)] group-hover:text-[var(--primary-purple)] block text-xs">Manager</span>
              <span className="text-[10px] text-[var(--text-secondary)] block">manager</span>
              <span className="text-[9px] text-[var(--text-muted)] block font-mono mt-0.5">ManagerPass123</span>
            </button>
            <button
              type="button"
              onClick={() => fillCredentials('staff', 'StaffPass123')}
              className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] hover:bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 text-left transition-all cursor-pointer shadow-2xs group"
            >
              <span className="font-bold text-[var(--text-primary)] group-hover:text-[var(--primary-purple)] block text-xs">Staff</span>
              <span className="text-[10px] text-[var(--text-secondary)] block">staff</span>
              <span className="text-[9px] text-[var(--text-muted)] block font-mono mt-0.5">StaffPass123</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
