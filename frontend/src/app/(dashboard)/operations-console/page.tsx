"use client";

import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { useChartTheme } from '../../../components/ui/chart-theme';
import { 
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, 
  Tooltip as RechartsTooltip, Legend, PieChart, Pie, Cell, BarChart, Bar 
} from 'recharts';
import { 
  Cpu, Sparkles, Play, CheckCircle, XCircle, Activity, TrendingUp, 
  AlertTriangle, Layers, Clock, ShieldAlert, RefreshCw, Check, X,
  Terminal, ShieldCheck, HelpCircle, Eye, ShoppingCart, Info, Award
} from 'lucide-react';

const Card = ({ children, className = '' }: any) => (
  <div className={`bg-[var(--bg-card)] border border-[var(--border-app)] rounded-xl overflow-hidden shadow-xs transition-all duration-300 hover:border-[var(--primary-purple)]/40 ${className}`}>
    {children}
  </div>
);

const CardHeader = ({ children, className = '' }: any) => (
  <div className={`p-4 flex flex-col space-y-1 border-b border-[var(--border-subtle)] bg-[var(--bg-table-header)] ${className}`}>
    {children}
  </div>
);

const CardTitle = ({ children, className = '' }: any) => (
  <h3 className={`text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5 ${className}`}>
    {children}
  </h3>
);

const CardContent = ({ children, className = '' }: any) => (
  <div className={`p-4 ${className}`}>
    {children}
  </div>
);

const Button = ({ children, className = '', onClick, disabled = false, variant = 'default' }: any) => (
  <button 
    onClick={onClick} 
    disabled={disabled}
    className={`inline-flex items-center justify-center rounded-lg text-xs font-bold transition-all h-9 px-4 py-2 cursor-pointer gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed ${
      variant === 'destructive' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] hover:opacity-90' : 
      variant === 'success' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] hover:opacity-90' : 
      variant === 'outline' ? 'bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)]' :
      'bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white shadow-xs'
    } ${className}`}
  >
    {children}
  </button>
);

const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <div className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[10px] font-bold tracking-wider uppercase ${
    variant === 'outline' ? 'border-[var(--border-app)] text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)]' : 
    variant === 'success' ? 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]' :
    variant === 'destructive' ? 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]' :
    variant === 'warning' ? 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]' :
    variant === 'info' ? 'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)]' :
    'border-[var(--primary-purple-subtle)] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]'
  } ${className}`}>
    {children}
  </div>
);

export default function CommandCenter() {
  const { user } = useAuthStore();
  const { success: showSuccess, error: showError, info: showInfo } = useToast();
  const chartTheme = useChartTheme();

  const [health, setHealth] = useState<any>(null);
  const [incidents, setIncidents] = useState<any[]>([]);
  const [decisions, setDecisions] = useState<any[]>([]);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [runs, setRuns] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [activeTab, setActiveTab] = useState<'timeline' | 'runs' | 'charts'>('timeline');

  const isStaff = user?.role === 'staff';

  const fetchCommandData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const [healthRes, incidentsRes, decisionsRes, timelineRes, analyticsRes, runsRes] = await Promise.all([
        api.orchestrator.getHealth().catch(() => null),
        api.orchestrator.getIncidents().catch(() => []),
        api.orchestrator.getDecisions().catch(() => []),
        api.orchestrator.getTimeline().catch(() => []),
        api.orchestrator.getAnalytics().catch(() => null),
        api.orchestrator.getRuns().catch(() => []),
      ]);

      if (healthRes) setHealth(healthRes);
      setIncidents(incidentsRes);
      setDecisions(decisionsRes);
      setTimeline(timelineRes);
      if (analyticsRes) setAnalytics(analyticsRes);
      setRuns(runsRes);
    } catch (err: any) {
      console.warn("Error fetching orchestrator metrics", err);
      showError("Failed to fetch Command Center data.");
    } finally {
      setLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    fetchCommandData();
  }, [fetchCommandData]);

  const triggerPipeline = async () => {
    if (isStaff) {
      showError("Access Denied: Staff cannot trigger autonomous runs.");
      return;
    }
    setRunningPipeline(true);
    showInfo("Initializing NSX Agent Fleet sequential execution...");
    try {
      const res = await api.orchestrator.runOrchestrator();
      showSuccess(`Pipeline run successfully! Health score is now ${res.health.overall_score.toFixed(1)}%`);
      await fetchCommandData(true);
    } catch (err: any) {
      showError(err.message || "Failed to execute orchestrated pipeline.");
    } finally {
      setRunningPipeline(false);
    }
  };

  const handleResolveIncident = async (id: number) => {
    if (isStaff) {
      showError("Access Denied: Staff cannot resolve incidents.");
      return;
    }
    try {
      await api.orchestrator.resolveIncident(id);
      showSuccess(`Incident #${id} resolved successfully.`);
      // Optimistically update list or refresh silently
      setIncidents(prev => prev.map(inc => inc.id === id ? { ...inc, status: 'Resolved' } : inc));
      fetchCommandData(true);
    } catch (err: any) {
      showError(err.message || "Failed to resolve incident.");
    }
  };

  const handleApproveDecision = async (id: number) => {
    if (isStaff) {
      showError("Access Denied: Staff cannot approve decisions.");
      return;
    }
    try {
      await api.orchestrator.approveDecision(id);
      showSuccess(`Executive decision #${id} approved.`);
      setDecisions(prev => prev.map(dec => dec.id === id ? { ...dec, status: 'Approved' } : dec));
      fetchCommandData(true);
    } catch (err: any) {
      showError(err.message || "Failed to approve decision.");
    }
  };

  const handleDismissDecision = async (id: number) => {
    if (isStaff) {
      showError("Access Denied: Staff cannot dismiss decisions.");
      return;
    }
    try {
      await api.orchestrator.dismissDecision(id);
      showInfo(`Decision #${id} dismissed.`);
      setDecisions(prev => prev.map(dec => dec.id === id ? { ...dec, status: 'Dismissed' } : dec));
      fetchCommandData(true);
    } catch (err: any) {
      showError(err.message || "Failed to dismiss decision.");
    }
  };

  // Status mapping colors & details
  const getSeverityVariant = (severity: string) => {
    switch (severity.toLowerCase()) {
      case 'critical': return 'destructive';
      case 'high': return 'warning';
      case 'medium': return 'warning';
      case 'low': return 'info';
      default: return 'outline';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority.toUpperCase()) {
      case 'P1': return 'text-[var(--state-error)] border-[var(--state-error-border)] bg-[var(--state-error-bg)]';
      case 'P2': return 'text-[var(--state-warning)] border-[var(--state-warning-border)] bg-[var(--state-warning-bg)]';
      case 'P3': return 'text-[var(--state-warning)] border-[var(--state-warning-border)] bg-[var(--state-warning-bg)]';
      default: return 'text-[var(--primary-purple)] border-[var(--border-app)] bg-[var(--primary-purple-subtle)]';
    }
  };

  if (loading && !health) {
    return (
      <div className="flex h-[70vh] items-center justify-center">
        <div className="text-center space-y-4">
          <Activity className="h-10 w-10 text-[var(--primary-purple)] animate-spin mx-auto" />
          <div className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] animate-pulse">
            COMMUNICATING WITH AUTONOMOUS WAREHOUSE ORCHESTRATOR...
          </div>
        </div>
      </div>
    );
  }

  // Pre-configured chart colors
  const CHART_COLORS = chartTheme.colors;
  const overallScore = health?.overall_score ?? 90.0;
  
  // Dynamic status text for system health
  const getHealthStatus = (score: number) => {
    if (score >= 90) return { label: 'OPTIMAL', color: 'text-[var(--state-success)]', bg: 'bg-[var(--state-success-bg)] border-[var(--state-success-border)]' };
    if (score >= 75) return { label: 'STABLE', color: 'text-[var(--primary-purple)]', bg: 'bg-[var(--primary-purple-subtle)] border-[var(--border-app)]' };
    if (score >= 50) return { label: 'DEGRADED', color: 'text-[var(--state-warning)]', bg: 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]' };
    return { label: 'CRITICAL WARNING', color: 'text-[var(--state-error)]', bg: 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]' };
  };

  const healthStatus = getHealthStatus(overallScore);

  // Prepare chart data for severity and decision distribution
  const severityChartData = analytics?.incidents_by_severity 
    ? Object.keys(analytics.incidents_by_severity).map((key) => ({
        name: key,
        value: analytics.incidents_by_severity[key]
      }))
    : [];

  const decisionsChartData = analytics?.decisions_by_type
    ? Object.keys(analytics.decisions_by_type).map((key) => ({
        name: key,
        value: analytics.decisions_by_type[key]
      }))
    : [];

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-6 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <Cpu size={22} className="text-[var(--primary-purple)]" />
            <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight uppercase">
              Orchestration Command Center
            </h2>
          </div>
          <div className="text-xs text-[var(--text-secondary)] mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span>Unified Autonomous Agent Governance Hub</span>
            <span className="hidden md:inline text-[var(--text-muted)]">|</span>
            <span className="flex items-center gap-1">
              <span className={`inline-block w-1.5 h-1.5 rounded-full ${runningPipeline ? 'bg-[var(--primary-purple)] animate-ping' : 'bg-[var(--state-success)] animate-pulse'}`}></span>
              Status: {runningPipeline ? 'Fleet Executing...' : 'Idle (Optimal)'}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            onClick={() => fetchCommandData(true)}
            disabled={runningPipeline}
            title="Refresh current state"
          >
            <RefreshCw size={14} className={runningPipeline ? 'animate-spin' : ''} />
          </Button>
          <Button 
            onClick={triggerPipeline} 
            disabled={runningPipeline || isStaff}
            className={`relative ${runningPipeline ? 'animate-pulse' : ''}`}
            variant="purple"
          >
            <Play size={14} className={runningPipeline ? 'animate-spin' : ''} />
            {runningPipeline ? 'EXECUTING FLEET...' : 'TRIGGER AUTO-RUN'}
          </Button>
        </div>
      </div>

      {/* Health Overview & Gauges */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Giant Health Card */}
        <Card className="lg:col-span-4 flex flex-col justify-between">
          <CardHeader>
            <CardTitle>System Health Summary</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col items-center justify-center p-6 text-center space-y-4">
            <div className="relative flex items-center justify-center">
              {/* Outer Glowing Circle */}
              <div className="absolute inset-0 rounded-full bg-[var(--primary-purple-subtle)] blur-xl"></div>
              
              {/* Pie/Ring visualization */}
              <div className="w-36 h-36 rounded-full border-4 border-[var(--primary-purple)]/30 flex flex-col items-center justify-center relative bg-[var(--bg-surface-elevated)] shadow-inner">
                <span className="text-[10px] text-[var(--text-secondary)] font-bold tracking-widest uppercase">OVERALL</span>
                <span className="text-4xl font-black text-[var(--text-primary)] font-mono mt-1">
                  {overallScore.toFixed(1)}%
                </span>
              </div>
            </div>

            <div className="text-center w-full">
              <div className={`inline-flex items-center rounded-lg border px-3 py-1 text-xs font-black tracking-widest uppercase ${healthStatus.bg} ${healthStatus.color}`}>
                SYSTEM STATE: {healthStatus.label}
              </div>
              <p className="text-[11px] text-[var(--text-secondary)] mt-2 px-4">
                Weighted aggregate of agent health metrics, real-time inventory mismatches, and resolved warehouse incidents.
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Component Health Grid */}
        <div className="lg:col-span-8 grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-4">
          {[
            { name: 'Inventory Health', score: health?.inventory_score, color: 'from-blue-500 to-indigo-500', desc: 'Stock levels & safety bounds' },
            { name: 'Expiry Integrity', score: health?.expiry_score, color: 'from-rose-500 to-pink-500', desc: 'Wastage & expiry logs' },
            { name: 'Promotion Health', score: health?.promotion_score, color: 'from-purple-500 to-pink-500', desc: 'Campaign ROI recovery' },
            { name: 'Vision Reliability', score: health?.vision_score, color: 'from-teal-500 to-emerald-500', desc: 'Stock counts mismatch' },
            { name: 'Demand Intelligence', score: health?.demand_score, color: 'from-violet-500 to-fuchsia-500', desc: 'Demand & stockouts forecasting' },
            { name: 'Procurement Health', score: health?.procurement_score ?? 95.0, color: 'from-amber-500 to-orange-500', desc: 'Reorder plan accuracy' },
            { name: 'Supplier Stability', score: health?.supplier_score ?? 90.0, color: 'from-cyan-500 to-sky-500', desc: 'Lead time & supplier delays' },
          ].map((c) => (
            <Card key={c.name} className="flex flex-col justify-between p-4 group">
              <div className="space-y-2">
                <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block leading-tight">{c.name}</span>
                <span className="text-2xl font-black text-[var(--text-primary)] font-mono block">
                  {c.score !== undefined ? `${c.score.toFixed(0)}%` : 'N/A'}
                </span>
                {/* Micro Progress Bar */}
                <div className="w-full bg-[var(--bg-surface-elevated)] h-1.5 rounded-full overflow-hidden border border-[var(--border-subtle)]">
                  <div 
                    className={`h-full bg-gradient-to-r ${c.color} transition-all duration-500`}
                    style={{ width: `${c.score ?? 0}%` }}
                  ></div>
                </div>
              </div>
              <span className="text-[10px] text-[var(--text-muted)] mt-2 block leading-snug group-hover:text-[var(--text-secondary)] transition-colors">
                {c.desc}
              </span>
            </Card>
          ))}
        </div>

      </div>

      {/* Incidents & Decisions */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        
        {/* Left Column: Incidents & Decisions */}
        <div className="xl:col-span-8 space-y-6">
          
          {/* Active Incidents Table */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-[var(--state-error)]">
                <AlertTriangle size={14} className="text-[var(--state-error)]" />
                Active Incidents Log ({incidents.filter(i => i.status === 'Active').length})
              </CardTitle>
              <Badge variant="destructive">REAL-TIME ALERTS</Badge>
            </CardHeader>
            <CardContent className="p-0">
              {incidents.filter(i => i.status === 'Active').length === 0 ? (
                <div className="p-8 text-center text-[var(--text-muted)] text-xs font-medium">
                  No active incidents recorded. System is running smoothly.
                </div>
              ) : (
                <div className="overflow-x-auto max-h-[350px] overflow-y-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="border-b border-[var(--border-app)] bg-[var(--bg-table-header)] text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                        <th className="p-4">Incident</th>
                        <th className="p-4">Impacted Product</th>
                        <th className="p-4">Details</th>
                        <th className="p-4">Action Plan</th>
                        <th className="p-4 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border-subtle)]">
                      {incidents.filter(i => i.status === 'Active').map((inc) => (
                        <tr key={inc.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                          <td className="p-4 space-y-1">
                            <div className="font-bold text-[var(--text-primary)]">{inc.incident_type}</div>
                            <Badge variant={getSeverityVariant(inc.severity)}>{inc.severity}</Badge>
                          </td>
                          <td className="p-4">
                            <span className="text-[var(--text-primary)] font-semibold">{inc.product_name || 'System-wide'}</span>
                            {inc.product_id && <span className="block text-[10px] text-[var(--text-muted)]">ID: {inc.product_id}</span>}
                          </td>
                          <td className="p-4 text-[var(--text-secondary)] max-w-[200px] truncate" title={inc.description}>
                            {inc.description}
                          </td>
                          <td className="p-4 text-[var(--state-success)] font-medium italic">
                            {inc.recommended_action}
                          </td>
                          <td className="p-4 text-right">
                            <Button 
                              variant="success" 
                              className="h-7 px-2.5 rounded text-[10px]"
                              onClick={() => handleResolveIncident(inc.id)}
                              disabled={isStaff}
                              title={isStaff ? "Manager or Admin required" : "Resolve this incident"}
                            >
                              <Check size={12} />
                              Resolve
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Executive Decisions */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-[var(--primary-purple)]">
                <ShieldAlert size={14} className="text-[var(--primary-purple)]" />
                Awaiting Executive Review ({decisions.filter(d => d.status === 'Pending').length})
              </CardTitle>
              <Badge>FLEET DECISIONS</Badge>
            </CardHeader>
            <CardContent className="space-y-4 max-h-[450px] overflow-y-auto pr-1">
              {decisions.filter(d => d.status === 'Pending').length === 0 ? (
                <div className="p-8 text-center text-[var(--text-muted)] text-xs font-medium">
                  No decisions currently pending manual override or approval.
                </div>
              ) : (
                decisions.filter(d => d.status === 'Pending').map((dec) => (
                  <div 
                    key={dec.id} 
                    className="p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] flex flex-col md:flex-row justify-between items-start md:items-center gap-4 hover:border-[var(--primary-purple)]/40 transition-colors"
                  >
                    <div className="space-y-2 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-black border uppercase ${getPriorityColor(dec.priority)}`}>
                          {dec.priority}
                        </span>
                        <Badge variant="outline">{dec.source_agent}</Badge>
                        <span className="text-[10px] text-[var(--text-muted)]">Confidence: {(dec.confidence * 100).toFixed(0)}%</span>
                      </div>
                      <h4 className="text-sm font-bold text-[var(--text-primary)] leading-snug">{dec.title}</h4>
                      <p className="text-xs text-[var(--text-secondary)]">{dec.description}</p>
                      <div className="text-[11px] text-[var(--state-success)] flex items-start gap-1">
                        <Info size={12} className="shrink-0 mt-0.5" />
                        <span>Recommended action: {dec.recommended_action}</span>
                      </div>
                    </div>
                    
                    <div className="flex gap-2 self-end md:self-center shrink-0">
                      <Button 
                        variant="destructive"
                        className="h-8 px-3 text-[10px] rounded"
                        onClick={() => handleDismissDecision(dec.id)}
                        disabled={isStaff}
                      >
                        <X size={12} />
                        Dismiss
                      </Button>
                      <Button 
                        variant="success"
                        className="h-8 px-3 text-[10px] rounded"
                        onClick={() => handleApproveDecision(dec.id)}
                        disabled={isStaff}
                      >
                        <Check size={12} />
                        Approve
                      </Button>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

        </div>

        {/* Right Column: Timeline & Execution Log */}
        <div className="xl:col-span-4 space-y-6">
          <Card className="h-full flex flex-col justify-between">
            <CardHeader className="p-0 border-b border-[var(--border-app)]">
              <div className="flex border-b border-[var(--border-subtle)]">
                {[
                  { id: 'timeline', label: 'Timeline', icon: Clock },
                  { id: 'runs', label: 'Fleet runs', icon: Terminal },
                  { id: 'charts', label: 'Visuals', icon: TrendingUp },
                ].map((tab) => {
                  const Icon = tab.icon;
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id as any)}
                      className={`flex-1 py-3 text-center text-xs font-black uppercase tracking-wider flex items-center justify-center gap-1.5 border-b-2 cursor-pointer transition-all ${
                        active 
                          ? 'border-[var(--primary-purple)] text-[var(--primary-purple)] bg-[var(--bg-card)]' 
                          : 'border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
                      }`}
                    >
                      <Icon size={12} />
                      {tab.label}
                    </button>
                  );
                })}
              </div>
            </CardHeader>
            <CardContent className="p-4 flex-1 overflow-y-auto max-h-[600px]">
              
              {/* Tab 1: Chronological Activity Timeline */}
              {activeTab === 'timeline' && (
                <div className="space-y-5">
                  {timeline.length === 0 ? (
                    <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                      No system events recorded. Run orchestrator to populate.
                    </div>
                  ) : (
                    timeline.slice(0, 15).map((t, idx) => (
                      <div key={t.id || idx} className="flex gap-3 text-xs items-start group">
                        <div className="flex flex-col items-center shrink-0">
                          <div className={`p-1.5 rounded-full ${
                            t.event_type === 'incident' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]' :
                            t.event_type === 'decision' ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--border-app)]' :
                            t.event_type === 'audit' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)]' :
                            'bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)]'
                          }`}>
                            {t.event_type === 'incident' && <AlertTriangle size={12} />}
                            {t.event_type === 'decision' && <Award size={12} />}
                            {t.event_type === 'audit' && <Eye size={12} />}
                            {t.event_type === 'expiry' && <Clock size={12} />}
                          </div>
                          {idx !== timeline.length - 1 && (
                            <div className="w-px h-10 bg-[var(--border-app)] mt-2 group-hover:bg-[var(--primary-purple)]/40 transition-colors"></div>
                          )}
                        </div>
                        <div className="space-y-1">
                          <div className="font-bold text-[var(--text-primary)] leading-tight">{t.title}</div>
                          <p className="text-[var(--text-secondary)] leading-snug">{t.description}</p>
                          {t.timestamp && (
                            <span className="text-[10px] text-[var(--text-muted)] block mt-1">
                              {new Date(t.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* Tab 2: Agent Fleet Execution Runs */}
              {activeTab === 'runs' && (
                <div className="space-y-3">
                  {runs.length === 0 ? (
                    <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                      No agent run logs found.
                    </div>
                  ) : (
                    runs.slice(0, 10).map((run, idx) => (
                      <div 
                        key={run.id || idx} 
                        className="p-3 rounded-lg border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] flex items-center justify-between text-xs"
                      >
                        <div className="space-y-1">
                          <span className="font-bold text-[var(--text-primary)] capitalize">{run.agent_name.replace('_', ' ')}</span>
                          <div className="text-[10px] text-[var(--text-secondary)] flex items-center gap-1.5">
                            <span>{run.execution_time.toFixed(2)}s</span>
                            <span>•</span>
                            <span>{run.records_processed} records</span>
                          </div>
                        </div>
                        <div className="flex flex-col items-end gap-1">
                          {run.execution_status.toLowerCase() === 'success' ? (
                            <Badge variant="success">SUCCESS</Badge>
                          ) : (
                            <Badge variant="destructive">FAILED</Badge>
                          )}
                          <span className="text-[10px] text-[var(--text-muted)]">
                            {new Date(run.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* Tab 3: Quick Distribution Charts */}
              {activeTab === 'charts' && (
                <div className="space-y-6 pt-2">
                  
                  {/* Severity Chart */}
                  {severityChartData.length > 0 && (
                    <div className="space-y-2">
                      <span className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-widest block">Incidents by Severity</span>
                      <div className="h-44 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie
                              data={severityChartData}
                              cx="50%"
                              cy="50%"
                              innerRadius={35}
                              outerRadius={55}
                              paddingAngle={4}
                              dataKey="value"
                              stroke={chartTheme.pieCellStroke}
                            >
                              {severityChartData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                              ))}
                            </Pie>
                            <RechartsTooltip contentStyle={chartTheme.tooltipStyle} itemStyle={chartTheme.tooltipItemStyle} labelStyle={chartTheme.tooltipLabelStyle} />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="flex flex-wrap justify-center gap-x-3 gap-y-1.5 text-[10px] font-bold text-[var(--text-secondary)] uppercase">
                        {severityChartData.map((item, idx) => (
                          <span key={item.name} className="flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: CHART_COLORS[idx % CHART_COLORS.length] }}></span>
                            {item.name}: {item.value}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Decisions Chart */}
                  {decisionsChartData.length > 0 && (
                    <div className="space-y-2">
                      <span className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-widest block">Decisions by Action Type</span>
                      <div className="h-44 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={decisionsChartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                            <XAxis dataKey="name" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                            <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 10 }} />
                            <RechartsTooltip contentStyle={chartTheme.tooltipStyle} itemStyle={chartTheme.tooltipItemStyle} labelStyle={chartTheme.tooltipLabelStyle} />
                            <Bar dataKey="value" fill={chartTheme.colors[0]} radius={[4, 4, 0, 0]}>
                              {decisionsChartData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                              ))}
                            </Bar>
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}

                  {severityChartData.length === 0 && decisionsChartData.length === 0 && (
                    <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                      No analytical data available yet.
                    </div>
                  )}

                </div>
              )}

            </CardContent>
          </Card>
        </div>

      </div>

      {/* Historical Health Trend Chart */}
      {analytics?.health_trends && analytics.health_trends.length > 0 && (
        <Card className="w-full">
          <CardHeader>
            <CardTitle>Fleet Health Performance Trends</CardTitle>
          </CardHeader>
          <CardContent className="p-6">
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.health_trends}>
                  <defs>
                    <linearGradient id="colorOverall" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.2}/>
                      <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridStroke} />
                  <XAxis dataKey="date" stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} />
                  <YAxis stroke={chartTheme.axisStroke} tick={{ fill: chartTheme.tickFill, fontSize: 11 }} domain={[60, 100]} />
                  <RechartsTooltip 
                    contentStyle={chartTheme.tooltipStyle}
                    itemStyle={chartTheme.tooltipItemStyle}
                    labelStyle={chartTheme.tooltipLabelStyle}
                  />
                  <Legend wrapperStyle={chartTheme.legendStyle} />
                  <Line type="monotone" dataKey="overall" name="Overall Health" stroke={chartTheme.colors[0]} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                  <Line type="monotone" dataKey="inventory" name="Inventory" stroke={chartTheme.colors[1]} strokeWidth={1.5} strokeDasharray="5 5" dot={false} />
                  <Line type="monotone" dataKey="expiry" name="Expiry Integrity" stroke={chartTheme.colors[4]} strokeWidth={1.5} strokeDasharray="5 5" dot={false} />
                  <Line type="monotone" dataKey="vision" name="Vision Accuracy" stroke={chartTheme.colors[2]} strokeWidth={1.5} strokeDasharray="5 5" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}

    </div>
  );
}
