'use client';

import { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';
import { useAuthStore } from '../../store/auth';
import { api } from '../../lib/api';
import { ToastProvider } from '../../components/ui/toast';
import { ThemeSwitcher } from '../../components/ui/theme-switcher';
import { 
  LayoutDashboard, 
  BarChart3, 
  Package, 
  Warehouse, 
  TrendingUp, 
  Users, 
  DollarSign, 
  Truck, 
  LogOut, 
  Bot, 
  FileCheck2, 
  Lightbulb, 
  LineChart, 
  Menu, 
  X,
  Bell,
  Shield,
  AlertTriangle,
  Scale,
  Cpu,
  ShoppingCart,
  Sparkles,
  Barcode,
  Tag,
  Brain,
  Rocket,
  Eye,
  PanelLeftClose,
  PanelLeftOpen,
  Building,
  Map,
  Search,
  CheckCircle2
} from 'lucide-react';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const { token, user, setUser, logout } = useAuthStore();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [isClient, setIsClient] = useState(false);
  const [authChecking, setAuthChecking] = useState(true);
  const [authTimeout, setAuthTimeout] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    setIsClient(true);
    let isMounted = true;

    // Safety timeout: if checking takes longer than 2.5 seconds, give the user an escape hatch
    const timeoutTimer = setTimeout(() => {
      if (isMounted) setAuthTimeout(true);
    }, 2500);

    const checkAuthentication = async () => {
      try {
        const storedToken = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
        const activeToken = (storedToken && storedToken !== 'null' && storedToken !== 'undefined' && storedToken.trim() !== '')
          ? storedToken
          : token;

        // If no token exists at all, redirect to login immediately
        if (!activeToken) {
          logout();
          if (typeof window !== 'undefined') {
            window.location.replace('/login');
          }
          return;
        }

        // Token exists. If user object is missing in store or localStorage, fetch from backend
        if (!user || !user.username) {
          try {
            const profile = await api.auth.me();
            if (profile && profile.username && isMounted) {
              setUser(profile);
              setAuthChecking(false);
              return;
            }
          } catch (err) {
            console.warn('[DashboardLayout] Token validation rejected by server:', err);
            logout();
            if (typeof window !== 'undefined') {
              window.location.replace('/login');
            }
            return;
          }
        }

        if (isMounted) {
          setAuthChecking(false);
        }
      } catch (err) {
        console.error('[DashboardLayout] Auth check error:', err);
        if (isMounted) {
          setAuthChecking(false);
        }
      }
    };

    checkAuthentication();

    return () => {
      isMounted = false;
      clearTimeout(timeoutTimer);
    };
  }, [token, user, setUser, logout]);

  if (!isClient || authChecking || !token || !user) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-[var(--bg-app)] text-[var(--text-primary)]">
        <div className="flex flex-col items-center gap-3 text-center px-4">
          <div className="h-9 w-9 animate-spin rounded-full border-3 border-[var(--primary-purple)]/30 border-t-[var(--primary-purple)]"></div>
          <span className="text-xs font-semibold text-[var(--text-secondary)] tracking-wider uppercase">
            {authTimeout ? 'Verifying credentials...' : 'Loading NeuroStackX...'}
          </span>
          {authTimeout && (
            <div className="mt-3 flex flex-col items-center gap-2">
              <p className="text-xs text-[var(--text-secondary)] max-w-xs">
                Authentication verification is taking longer than expected.
              </p>
              <button
                type="button"
                onClick={() => {
                  logout();
                  window.location.href = '/login';
                }}
                className="mt-1 px-4 py-2 rounded-xl bg-[var(--btn-primary)] text-white text-xs font-bold hover:bg-[var(--btn-primary-hover)] transition-colors shadow-sm cursor-pointer"
              >
                Go to Sign In
              </button>
            </div>
          )}
        </div>
      </div>
    );
  }

  // 1. OPERATIONS
  const operationsNavItems = [
    { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, roles: ['admin', 'manager', 'staff'] },
    { name: 'Analytics', href: '/analytics', icon: BarChart3, roles: ['admin', 'manager'] },
    { name: 'Products', href: '/products', icon: Package, roles: ['admin', 'manager', 'staff'] },
    { name: 'Inventory', href: '/inventory', icon: Warehouse, roles: ['admin', 'manager', 'staff'] },
    { name: 'Registration Center', href: '/registration-center', icon: Barcode, roles: ['admin', 'manager', 'staff'] },
    { name: 'Sales', href: '/sales', icon: TrendingUp, roles: ['admin', 'manager'] },
    { name: 'Suppliers', href: '/suppliers', icon: Truck, roles: ['admin', 'manager', 'staff'] },
    { name: 'Procurement (Auto)', href: '/procurement-center', icon: ShoppingCart, roles: ['admin', 'manager'] },
    { name: 'Expenses', href: '/expenses', icon: DollarSign, roles: ['admin', 'manager'] },
    { name: 'User Control', href: '/users', icon: Users, roles: ['admin'] },
  ];

  // 2. AI AGENT CENTER
  const aiNavItems = [
    { name: 'Executive Brain', href: '/executive-brain', icon: Brain, roles: ['admin', 'manager', 'staff'] },
    { name: 'Enterprise Center', href: '/enterprise-center', icon: Building, roles: ['admin', 'manager', 'staff'] },
    { name: 'Network Center', href: '/network-center', icon: Map, roles: ['admin', 'manager', 'staff'] },
    { name: 'Business Intelligence', href: '/business-intelligence', icon: BarChart3, roles: ['admin', 'manager', 'staff'] },
    { name: 'AI Center', href: '/ai-center', icon: Bot, roles: ['admin', 'manager', 'staff'] },
    { name: 'Predictive Center', href: '/predictive-center', icon: TrendingUp, roles: ['admin', 'manager', 'staff'] },
    { name: 'Vision Center', href: '/vision-center', icon: Eye, roles: ['admin', 'manager', 'staff'] },
    { name: 'Executive Assistant', href: '/executive-assistant', icon: Sparkles, roles: ['admin', 'manager', 'staff'] },
    { name: 'Recommendations', href: '/recommendations', icon: Lightbulb, roles: ['admin', 'manager', 'staff'] },
    { name: 'Demand Forecasts', href: '/forecasts', icon: LineChart, roles: ['admin', 'manager', 'staff'] },
    { name: 'Executive Decisions', href: '/executive-ai', icon: FileCheck2, roles: ['admin', 'manager', 'staff'] },
  ];

  // 3. SPECIALIZED INTELLIGENCE
  const specializedNavItems = [
    { name: 'Inventory Agent', href: '/inventory-agent', icon: Shield, roles: ['admin', 'manager', 'staff'] },
    { name: 'Cost Agent', href: '/cost-agent', icon: DollarSign, roles: ['admin', 'manager', 'staff'] },
    { name: 'Risk Agent', href: '/risk-agent', icon: AlertTriangle, roles: ['admin', 'manager', 'staff'] },
    { name: 'Slow Moving Agent', href: '/slow-moving-agent', icon: Scale, roles: ['admin', 'manager', 'staff'] },
    { name: 'Expiry Center', href: '/expiry-center', icon: AlertTriangle, roles: ['admin', 'manager', 'staff'] },
    { name: 'Promotion Center', href: '/promotion-center', icon: Tag, roles: ['admin', 'manager', 'staff'] },
    { name: 'Fast Moving Center', href: '/fast-moving-center', icon: Rocket, roles: ['admin', 'manager', 'staff'] },
  ];

  // 4. SYSTEM
  const systemNavItems = [
    { name: 'Command Center', href: '/command-center', icon: Cpu, roles: ['admin', 'manager', 'staff'] },
    { name: 'Warehouse Twin', href: '/warehouse-twin', icon: Warehouse, roles: ['admin', 'manager', 'staff'] },
    { name: 'IoT Command Center', href: '/iot-command-center', icon: Cpu, roles: ['admin', 'manager', 'staff'] },
    { name: 'Autonomous Orchestrator', href: '/orchestrator-center', icon: Cpu, roles: ['admin', 'manager', 'staff'] },
    { name: 'Test Lab (NTL)', href: '/test-lab', icon: Rocket, roles: ['admin', 'manager', 'staff'] },
  ];

  const allNavItems = [
    ...operationsNavItems,
    ...aiNavItems,
    ...specializedNavItems,
    ...systemNavItems,
  ];

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  const currentItem = allNavItems.find(item => item.href === pathname);
  const pageTitle = currentItem ? currentItem.name : 'NeuroStackX';

  return (
    <ToastProvider>
      <div className="flex h-screen w-screen bg-[var(--bg-app)] text-[var(--text-primary)] font-sans overflow-hidden">
      
      {/* 1. SIDEBAR - DESKTOP */}
      <aside className={`hidden lg:flex flex-col border-r border-[var(--border-app)] bg-[var(--bg-sidebar)] backdrop-blur-xl shrink-0 transition-all duration-300 ease-in-out ${sidebarCollapsed ? 'w-[72px] items-center' : 'w-64'}`}>
        {/* Brand Header */}
        <div className={`h-16 flex items-center border-b border-[var(--border-app)] w-full ${sidebarCollapsed ? 'justify-center' : 'px-5 justify-between'}`}>
          {!sidebarCollapsed && (
            <Link href="/dashboard" className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-[#7652E8] to-[#4F8CFF] flex items-center justify-center text-white shadow-sm shadow-violet-500/25">
                <Bot size={18} />
              </div>
              <span className="font-extrabold tracking-wider text-base text-[var(--text-primary)] truncate">
                NeuroStack<span className="text-[var(--primary-purple)]">X</span>
              </span>
            </Link>
          )}
          <button 
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)} 
            className="p-1.5 text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--bg-card)] hover:bg-[var(--bg-hover)] border border-[var(--border-app)] rounded-lg transition-colors cursor-pointer shrink-0 shadow-2xs"
            title={sidebarCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}
          </button>
        </div>

        {/* Navigation Modules */}
        <div className={`flex-1 overflow-y-auto overflow-x-hidden py-5 space-y-6 w-full ${sidebarCollapsed ? 'px-2' : 'px-3.5'}`}>
          
          {/* Operations Group */}
          <div>
            {!sidebarCollapsed ? (
              <span className="px-3 text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">
                Operations
              </span>
            ) : (
              <div className="w-full flex justify-center mb-2.5">
                <div className="h-px w-6 bg-[var(--border-app)]"></div>
              </div>
            )}
            <nav className="space-y-0.5">
              {operationsNavItems.map((item) => {
                if (!item.roles.includes(user.role)) return null;
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    title={sidebarCollapsed ? item.name : undefined}
                    className={`flex items-center rounded-xl text-xs font-medium transition-all ${
                      sidebarCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3 py-2'
                    } ${
                      active 
                        ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-semibold border-l-2 border-[var(--primary-purple)] shadow-2xs' 
                        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] border-l-2 border-transparent'
                    }`}
                  >
                    <Icon size={16} className={active ? 'text-[var(--primary-purple)] shrink-0' : 'text-[var(--text-muted)] shrink-0'} />
                    {!sidebarCollapsed && <span className="truncate">{item.name}</span>}
                  </Link>
                );
              })}
            </nav>
          </div>

          {/* AI Agent Center Group */}
          <div>
            {!sidebarCollapsed ? (
              <span className="px-3 text-[10px] font-bold text-[var(--primary-purple)] uppercase tracking-wider block mb-2 flex items-center gap-1">
                <Sparkles size={11} />
                <span>AI Agent Center</span>
              </span>
            ) : (
              <div className="w-full flex justify-center mb-2.5">
                <Sparkles size={12} className="text-[var(--primary-purple)]" />
              </div>
            )}
            <nav className="space-y-0.5">
              {aiNavItems.map((item) => {
                if (!item.roles.includes(user.role)) return null;
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    title={sidebarCollapsed ? item.name : undefined}
                    className={`flex items-center rounded-xl text-xs font-medium transition-all ${
                      sidebarCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3 py-2'
                    } ${
                      active 
                        ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-semibold border-l-2 border-[var(--primary-purple)] shadow-2xs' 
                        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] border-l-2 border-transparent'
                    }`}
                  >
                    <Icon size={16} className={active ? 'text-[var(--primary-purple)] shrink-0' : 'text-[var(--text-muted)] shrink-0'} />
                    {!sidebarCollapsed && <span className="truncate">{item.name}</span>}
                  </Link>
                );
              })}
            </nav>
          </div>

          {/* Specialized Intelligence Group */}
          <div>
            {!sidebarCollapsed ? (
              <span className="px-3 text-[10px] font-bold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider block mb-2 flex items-center gap-1">
                <Cpu size={11} />
                <span>Specialized Intelligence</span>
              </span>
            ) : (
              <div className="w-full flex justify-center mb-2.5">
                <Cpu size={12} className="text-emerald-500" />
              </div>
            )}
            <nav className="space-y-0.5">
              {specializedNavItems.map((item) => {
                if (!item.roles.includes(user.role)) return null;
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    title={sidebarCollapsed ? item.name : undefined}
                    className={`flex items-center rounded-xl text-xs font-medium transition-all ${
                      sidebarCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3 py-2'
                    } ${
                      active 
                        ? 'bg-emerald-50 dark:bg-emerald-950/30 text-emerald-700 dark:text-emerald-300 font-semibold border-l-2 border-emerald-500 shadow-2xs' 
                        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] border-l-2 border-transparent'
                    }`}
                  >
                    <Icon size={16} className={active ? 'text-emerald-600 dark:text-emerald-400 shrink-0' : 'text-[var(--text-muted)] shrink-0'} />
                    {!sidebarCollapsed && <span className="truncate">{item.name}</span>}
                  </Link>
                );
              })}
            </nav>
          </div>

          {/* System & Operations Control */}
          <div>
            {!sidebarCollapsed ? (
              <span className="px-3 text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">
                System Control
              </span>
            ) : (
              <div className="w-full flex justify-center mb-2.5">
                <div className="h-px w-6 bg-[var(--border-app)]"></div>
              </div>
            )}
            <nav className="space-y-0.5">
              {systemNavItems.map((item) => {
                if (!item.roles.includes(user.role)) return null;
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.name}
                    href={item.href}
                    title={sidebarCollapsed ? item.name : undefined}
                    className={`flex items-center rounded-xl text-xs font-medium transition-all ${
                      sidebarCollapsed ? 'justify-center p-2.5' : 'gap-3 px-3 py-2'
                    } ${
                      active 
                        ? 'bg-blue-50 dark:bg-blue-950/30 text-blue-700 dark:text-blue-300 font-semibold border-l-2 border-blue-500 shadow-2xs' 
                        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] border-l-2 border-transparent'
                    }`}
                  >
                    <Icon size={16} className={active ? 'text-blue-600 dark:text-blue-400 shrink-0' : 'text-[var(--text-muted)] shrink-0'} />
                    {!sidebarCollapsed && <span className="truncate">{item.name}</span>}
                  </Link>
                );
              })}
            </nav>
          </div>
        </div>

        {/* Footer Profile & Logout */}
        <div className={`p-3.5 border-t border-[var(--border-app)] bg-[var(--bg-card)]/60 w-full ${sidebarCollapsed ? 'flex justify-center' : ''}`}>
          <div className={`flex items-center ${sidebarCollapsed ? 'justify-center' : 'justify-between'}`}>
            {!sidebarCollapsed && (
              <div className="flex flex-col min-w-0 pr-2">
                <span className="text-xs font-semibold text-[var(--text-primary)] truncate capitalize">{user.username}</span>
                <span className="text-[10px] font-semibold text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/20 px-2 py-0.5 rounded-full uppercase tracking-wider w-max mt-0.5">
                  {user.role}
                </span>
              </div>
            )}
            <button
              onClick={handleLogout}
              className="p-2 text-[var(--text-secondary)] hover:text-rose-500 hover:bg-rose-500/10 border border-transparent hover:border-rose-500/20 rounded-lg transition-colors cursor-pointer shrink-0"
              title="Logout"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* 2. SIDEBAR - MOBILE DRAWER */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden bg-slate-900/40 backdrop-blur-xs">
          <aside className="w-72 bg-[var(--bg-card)] border-r border-[var(--border-app)] p-5 flex flex-col justify-between shadow-2xl animate-fade-in text-[var(--text-primary)]">
            <div className="overflow-y-auto">
              <div className="flex items-center justify-between pb-4 mb-4 border-b border-[var(--border-app)]">
                <div className="flex items-center gap-2.5">
                  <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-[#7652E8] to-[#4F8CFF] flex items-center justify-center text-white">
                    <Bot size={18} />
                  </div>
                  <span className="font-extrabold tracking-wider text-base text-[var(--text-primary)]">
                    NeuroStack<span className="text-[var(--primary-purple)]">X</span>
                  </span>
                </div>
                <button onClick={() => setMobileMenuOpen(false)} className="p-1.5 text-[var(--text-secondary)] hover:text-[var(--text-primary)] rounded-lg">
                  <X size={18} />
                </button>
              </div>

              <div className="space-y-5">
                <div>
                  <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">Operations</span>
                  <nav className="space-y-0.5">
                    {operationsNavItems.map((item) => {
                      if (!item.roles.includes(user.role)) return null;
                      const Icon = item.icon;
                      return (
                        <Link
                          key={item.name}
                          href={item.href}
                          onClick={() => setMobileMenuOpen(false)}
                          className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium ${
                            pathname === item.href ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-semibold' : 'text-[var(--text-secondary)]'
                          }`}
                        >
                          <Icon size={16} />
                          <span>{item.name}</span>
                        </Link>
                      );
                    })}
                  </nav>
                </div>

                <div>
                  <span className="text-[10px] font-bold text-[var(--primary-purple)] uppercase tracking-wider block mb-2">AI Agents</span>
                  <nav className="space-y-0.5">
                    {aiNavItems.map((item) => {
                      if (!item.roles.includes(user.role)) return null;
                      const Icon = item.icon;
                      return (
                        <Link
                          key={item.name}
                          href={item.href}
                          onClick={() => setMobileMenuOpen(false)}
                          className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium ${
                            pathname === item.href ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-semibold' : 'text-[var(--text-secondary)]'
                          }`}
                        >
                          <Icon size={16} />
                          <span>{item.name}</span>
                        </Link>
                      );
                    })}
                  </nav>
                </div>

                <div>
                  <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider block mb-2">Specialized Intelligence</span>
                  <nav className="space-y-0.5">
                    {specializedNavItems.map((item) => {
                      if (!item.roles.includes(user.role)) return null;
                      const Icon = item.icon;
                      return (
                        <Link
                          key={item.name}
                          href={item.href}
                          onClick={() => setMobileMenuOpen(false)}
                          className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium ${
                            pathname === item.href ? 'bg-emerald-50 dark:bg-emerald-950/30 text-emerald-700 dark:text-emerald-300 font-semibold' : 'text-[var(--text-secondary)]'
                          }`}
                        >
                          <Icon size={16} />
                          <span>{item.name}</span>
                        </Link>
                      );
                    })}
                  </nav>
                </div>

                <div>
                  <span className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block mb-2">System Control</span>
                  <nav className="space-y-0.5">
                    {systemNavItems.map((item) => {
                      if (!item.roles.includes(user.role)) return null;
                      const Icon = item.icon;
                      return (
                        <Link
                          key={item.name}
                          href={item.href}
                          onClick={() => setMobileMenuOpen(false)}
                          className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs font-medium ${
                            pathname === item.href ? 'bg-blue-50 dark:bg-blue-950/30 text-blue-700 dark:text-blue-300 font-semibold' : 'text-[var(--text-secondary)]'
                          }`}
                        >
                          <Icon size={16} />
                          <span>{item.name}</span>
                        </Link>
                      );
                    })}
                  </nav>
                </div>
              </div>
            </div>

            <div className="pt-4 border-t border-[var(--border-app)] flex items-center justify-between">
              <div className="flex flex-col">
                <span className="text-xs font-semibold text-[var(--text-primary)] capitalize">{user.username}</span>
                <span className="text-[10px] text-[var(--primary-purple)] font-bold uppercase tracking-wider">{user.role}</span>
              </div>
              <button onClick={handleLogout} className="p-2 text-[var(--text-secondary)] hover:text-rose-500">
                <LogOut size={16} />
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* 3. MAIN WORKSPACE CONTAINER */}
      <div className="flex-1 flex flex-col min-w-0 transition-all duration-300 overflow-hidden">
        {/* Modern Enterprise Top Header */}
        <header className="h-16 flex items-center justify-between px-6 border-b border-[var(--border-app)] bg-[var(--bg-header)] backdrop-blur-md transition-all shrink-0">
          <div className="flex items-center gap-4 flex-1 max-w-xl">
            {/* Mobile Menu Toggle */}
            <button 
              onClick={() => setMobileMenuOpen(true)} 
              className="lg:hidden p-2 text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] rounded-xl transition-colors cursor-pointer"
            >
              <Menu size={18} />
            </button>
            
            {/* Page Title */}
            <h1 className="text-base font-bold text-[var(--text-primary)] tracking-tight hidden sm:block whitespace-nowrap">{pageTitle}</h1>
            <div className="hidden sm:block h-4 w-px bg-[var(--border-app)]"></div>

            {/* Command Cockpit Search Bar */}
            <div className="relative w-full max-w-sm hidden md:block">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search products, SKUs, orders, telemetry..."
                className="w-full h-8.5 pl-8.5 pr-8 text-xs bg-[var(--bg-input)] hover:bg-[var(--bg-card)] focus:bg-[var(--bg-card)] border border-[var(--border-app)] focus:border-[var(--border-focus)] rounded-xl outline-none transition-all placeholder:text-[var(--text-placeholder)] text-[var(--text-primary)] shadow-2xs"
              />
              <kbd className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[9px] font-mono text-[var(--text-muted)] bg-[var(--bg-card)] border border-[var(--border-app)] px-1.5 py-0.5 rounded shadow-2xs">
                ⌘K
              </kbd>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Warehouse Local Node Indicator */}
            <div className="hidden sm:flex flex-col items-end text-right pr-2">
              <span className="text-[11px] font-semibold text-[var(--text-primary)]">Warehouse Local Node</span>
              <span className="text-[10px] text-emerald-600 dark:text-emerald-400 flex items-center gap-1 font-medium">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                API Connected
              </span>
            </div>

            {/* Global Theme Switcher (Light / Dark / System) */}
            <ThemeSwitcher />

            {/* Notification Bell */}
            <button 
              className="relative p-2 text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] border border-[var(--border-app)] rounded-xl transition-colors cursor-pointer shadow-2xs"
              title="Notifications"
            >
              <Bell size={16} />
              <span className="absolute top-1.5 right-1.5 h-1.5 w-1.5 rounded-full bg-[var(--primary-purple)]"></span>
            </button>

            {/* User Profile Chip */}
            <div className="flex items-center gap-2 pl-2 border-l border-[var(--border-app)]">
              <div className="w-8 h-8 rounded-full bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/30 flex items-center justify-center text-[var(--primary-purple)] text-xs font-bold uppercase shadow-2xs">
                {user.username.charAt(0)}
              </div>
            </div>
          </div>
        </header>

        {/* Content Page Body with Adaptive Theme Background */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8 max-w-7xl w-full mx-auto animate-fade-in bg-[var(--bg-app)] text-[var(--text-primary)]">
          {children}
        </main>
      </div>
      </div>
    </ToastProvider>
  );
}
