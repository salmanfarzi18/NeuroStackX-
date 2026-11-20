'use client';

import { useState, useEffect } from 'react';
import { 
  Building, 
  Shield, 
  Search, 
  RefreshCw, 
  Info,
  Server,
  Database,
  Download,
  AlertCircle,
  AlertTriangle,
  Clock
} from 'lucide-react';
import { api } from '../../../lib/api';

export default function EnterpriseCenterPage() {
  const [loading, setLoading] = useState(true);
  const [rebuilding, setRebuilding] = useState(false);
  
  const [activeTab, setActiveTab] = useState('dashboard');
  
  const [dashboard, setDashboard] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [activity, setActivity] = useState<any[]>([]);
  const [readiness, setReadiness] = useState<any>(null);
  const [graph, setGraph] = useState<any>(null);
  const [performance, setPerformance] = useState<any[]>([]);
  const [quality, setQuality] = useState<any>(null);
  const [audit, setAudit] = useState<any[]>([]);
  
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);

  const [explainDecision, setExplainDecision] = useState<any>(null);
  const [notifFilter, setNotifFilter] = useState('');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [
        dashData,
        healthData,
        timelineData,
        notifData,
        activityData,
        readinessData,
        graphData,
        perfData,
        qualityData,
        auditData
      ] = await Promise.all([
        api.enterprise.getDashboard(),
        api.enterprise.getHealth(),
        api.enterprise.getTimeline(),
        api.enterprise.getNotifications(notifFilter || undefined),
        api.enterprise.getActivity(),
        api.enterprise.getReadiness(),
        api.enterprise.getKnowledgeGraph(),
        api.enterprise.getAgentPerformance(),
        api.enterprise.getDataQuality(),
        api.enterprise.getAudit()
      ]);

      setDashboard(dashData);
      setHealth(healthData);
      setTimeline(timelineData);
      setNotifications(notifData);
      setActivity(activityData);
      setReadiness(readinessData);
      setGraph(graphData);
      setPerformance(perfData);
      setQuality(qualityData);
      setAudit(auditData);
    } catch (e) {
      console.warn("Error loading enterprise intelligence layer:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [notifFilter]);

  const triggerRebuild = async () => {
    try {
      setRebuilding(true);
      await api.enterprise.rebuildIndex();
      await fetchData();
    } catch (e) {
      alert("Failed to rebuild search index: " + e);
    } finally {
      setRebuilding(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    try {
      setSearching(true);
      const res = await api.enterprise.search(searchQuery);
      setSearchResults(res);
    } catch (e) {
      console.warn("Search failed:", e);
    } finally {
      setSearching(false);
    }
  };

  const updateNotifStatus = async (id: number, status: string) => {
    try {
      await api.enterprise.updateNotificationStatus(id, status);
      fetchData();
    } catch (e) {
      alert("Failed to update status: " + e);
    }
  };

  const exportTimeline = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(timeline, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", "nsx_enterprise_timeline.json");
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  const getPriorityBadgeColor = (prio: string) => {
    switch (prio.toLowerCase()) {
      case 'critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)]';
      case 'high': return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border border-[var(--state-warning-border)]';
      case 'medium': return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border border-[var(--state-info-border)]';
      default: return 'bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)]';
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center min-h-[500px]">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-t-transparent border-[var(--primary-purple)]"></div>
        <p className="mt-4 text-[var(--text-secondary)] text-xs font-semibold uppercase tracking-wider">
          Synchronizing shared memory & scanning platform registry...
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[var(--text-primary)] flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Building size={18} />
            </div>
            <span>Enterprise Control Center</span>
          </h1>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            NeuroStackX (NSX) Stabilization, Unified Analytics, and Shared Memory.
          </p>
        </div>
        <button
          onClick={triggerRebuild}
          disabled={rebuilding}
          className="flex items-center gap-2 px-4 py-2.5 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white text-xs font-bold rounded-xl shadow-sm cursor-pointer transition-all"
        >
          <RefreshCw className={`w-4 h-4 ${rebuilding ? 'animate-spin' : ''}`} />
          <span>{rebuilding ? 'Rebuilding Index...' : 'Rebuild Search Graph'}</span>
        </button>
      </div>

      {/* Grid Sub-navigation tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[var(--border-app)] pb-4">
        {[
          { id: 'dashboard', name: 'Dashboard' },
          { id: 'timeline', name: 'Timeline' },
          { id: 'notifications', name: 'Notification Center' },
          { id: 'performance', name: 'Agent Performance' },
          { id: 'health', name: 'System Health' },
          { id: 'audit', name: 'Audit Trail' },
          { id: 'search', name: 'Global Search' },
          { id: 'graph', name: 'Knowledge Graph' },
          { id: 'readiness', name: 'Readiness Center' },
          { id: 'quality', name: 'Data Quality' },
          { id: 'activity', name: 'Activity Feed' }
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3.5 py-1.5 text-xs font-semibold rounded-xl transition-all cursor-pointer border ${
              activeTab === tab.id 
                ? 'bg-[var(--btn-primary)] text-white border-[var(--btn-primary)] shadow-xs' 
                : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            {tab.name}
          </button>
        ))}
      </div>

      {/* Tab A: Executive Unified Dashboard */}
      {activeTab === 'dashboard' && dashboard && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
            <div className="glass-card p-5">
              <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Platform Health</span>
              <h3 className="text-2xl font-black text-[var(--state-success)] font-mono mt-1.5">{dashboard.health_score}%</h3>
              <p className="text-[11px] text-[var(--text-muted)] mt-1">Host/database diagnostic</p>
            </div>
            
            <div className="glass-card p-5">
              <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Enterprise Readiness</span>
              <h3 className="text-2xl font-black text-[var(--primary-purple)] font-mono mt-1.5">{dashboard.readiness_score}%</h3>
              <p className="text-[11px] text-[var(--text-muted)] mt-1">Compliance score</p>
            </div>

            <div className="glass-card p-5">
              <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Unread Warnings</span>
              <h3 className="text-2xl font-black text-[var(--state-warning)] font-mono mt-1.5">{dashboard.unread_notifications}</h3>
              <p className="text-[11px] text-[var(--text-muted)] mt-1">Urgent alerts</p>
            </div>

            <div className="glass-card p-5">
              <span className="text-[var(--text-secondary)] text-[11px] font-bold uppercase tracking-wider">Shared Memory Logs</span>
              <h3 className="text-2xl font-black text-[var(--state-info)] font-mono mt-1.5">{dashboard.shared_memory_count}</h3>
              <p className="text-[11px] text-[var(--text-muted)] mt-1">Decisions tracked</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="glass-card p-6 space-y-4">
              <h3 className="font-bold text-[var(--text-primary)] text-sm">Resource Monitors</h3>
              <div className="space-y-3.5 text-xs">
                <div>
                  <div className="flex justify-between mb-1.5 text-[var(--text-secondary)]">
                    <span>CPU Utilization</span>
                    <span className="text-[var(--text-primary)] font-mono font-bold">{dashboard.system_status.cpu}%</span>
                  </div>
                  <div className="w-full bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] h-2 rounded-full overflow-hidden">
                    <div className="bg-[var(--primary-purple)] h-full rounded-full" style={{ width: `${dashboard.system_status.cpu}%` }}></div>
                  </div>
                </div>
                <div>
                  <div className="flex justify-between mb-1.5 text-[var(--text-secondary)]">
                    <span>Memory Utilization</span>
                    <span className="text-[var(--text-primary)] font-mono font-bold">{dashboard.system_status.memory}%</span>
                  </div>
                  <div className="w-full bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] h-2 rounded-full overflow-hidden">
                    <div className="bg-blue-500 h-full rounded-full" style={{ width: `${dashboard.system_status.memory}%` }}></div>
                  </div>
                </div>
                <div>
                  <div className="flex justify-between mb-1.5 text-[var(--text-secondary)]">
                    <span>Disk Utilization</span>
                    <span className="text-[var(--text-primary)] font-mono font-bold">{dashboard.system_status.disk}%</span>
                  </div>
                  <div className="w-full bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] h-2 rounded-full overflow-hidden">
                    <div className="bg-amber-500 h-full rounded-full" style={{ width: `${dashboard.system_status.disk}%` }}></div>
                  </div>
                </div>
              </div>
            </div>

            <div className="glass-card p-6 space-y-4">
              <h3 className="font-bold text-[var(--text-primary)] text-sm">Logistics Health Indices</h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[11px] block">Database Status</span>
                  <span className="text-[var(--text-primary)] font-bold mt-1 flex items-center gap-1.5">
                    <Database size={13} className="text-[var(--state-success)]" />
                    {dashboard.system_status.database}
                  </span>
                </div>
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[11px] block">WebSocket Gateway</span>
                  <span className="text-[var(--text-primary)] font-bold mt-1 flex items-center gap-1.5">
                    <Server size={13} className="text-[var(--state-success)]" />
                    {dashboard.system_status.websocket}
                  </span>
                </div>
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[11px] block">Scheduler Broker</span>
                  <span className="text-[var(--text-primary)] font-bold mt-1 flex items-center gap-1.5">
                    <Clock size={13} className="text-[var(--state-success)]" />
                    {dashboard.system_status.scheduler}
                  </span>
                </div>
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[11px] block">Search Index Size</span>
                  <span className="text-[var(--text-primary)] font-bold mt-1 flex items-center gap-1.5">
                    <Search size={13} className="text-[var(--primary-purple)]" />
                    {dashboard.search_index_metrics} Items
                  </span>
                </div>
              </div>
            </div>

            <div className="glass-card p-6 flex flex-col justify-between">
              <div>
                <h3 className="font-bold text-[var(--text-primary)] text-sm">Compliance & Audit Status</h3>
                <p className="text-xs text-[var(--text-secondary)] mt-2 leading-relaxed">
                  System operations are validated and traced across all intelligence layers. Platform readiness stands at {dashboard.readiness_score}%, meeting all standard constraints.
                </p>
              </div>
              <div className="pt-4 flex items-center gap-3">
                <span className="p-2.5 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 rounded-xl"><Shield size={20} /></span>
                <div>
                  <h4 className="text-xs font-bold text-[var(--text-primary)]">Full Traceability Enabled</h4>
                  <p className="text-[11px] text-[var(--text-muted)] mt-0.5">Every AI decision is logged in shared memory.</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab B: Enterprise Timeline */}
      {activeTab === 'timeline' && (
        <div className="glass-card p-6 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h3 className="font-bold text-sm text-[var(--text-primary)]">Unified Logistical Event Timeline</h3>
              <p className="text-xs text-[var(--text-secondary)]">Consolidated history from Vision, IoT, predictions, and agent decisions.</p>
            </div>
            <button
              onClick={exportTimeline}
              className="flex items-center gap-1.5 px-3.5 py-2 bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] text-xs font-bold text-[var(--text-primary)] rounded-xl border border-[var(--border-app)] cursor-pointer"
            >
              <Download size={13} />
              Export Timeline
            </button>
          </div>

          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Timestamp</th>
                  <th className="py-3.5 px-4">Source Agent</th>
                  <th className="py-3.5 px-4">Target Agent</th>
                  <th className="py-3.5 px-4">Event Description</th>
                  <th className="py-3.5 px-4">Priority</th>
                  <th className="py-3.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {timeline.map((row) => (
                  <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                    <td className="py-3.5 px-4 text-[var(--text-secondary)] font-mono">
                      {new Date(row.timestamp).toLocaleDateString()} {new Date(row.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="py-3.5 px-4 text-[var(--text-primary)] font-bold">{row.source_agent}</td>
                    <td className="py-3.5 px-4 text-[var(--text-secondary)]">{row.target_agent || 'N/A'}</td>
                    <td className="py-3.5 px-4 text-[var(--text-primary)] font-medium">{row.event}</td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${getPriorityBadgeColor(row.priority)}`}>
                        {row.priority}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={`text-xs font-bold ${row.status === 'Completed' ? 'text-[var(--state-success)]' : 'text-[var(--state-warning)]'}`}>
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab C: Notification Center */}
      {activeTab === 'notifications' && (
        <div className="glass-card p-6 space-y-6">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-[var(--border-subtle)] pb-4">
            <div>
              <h3 className="font-bold text-sm text-[var(--text-primary)]">System Notification Center</h3>
              <p className="text-xs text-[var(--text-secondary)]">Urgent notifications, pins, and warning flags across the fleet.</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {['', 'Unread', 'Read', 'Pinned', 'Resolved', 'Archived'].map((status) => (
                <button
                  key={status}
                  onClick={() => setNotifFilter(status)}
                  className={`px-3 py-1 text-[11px] font-bold rounded-lg border transition-all cursor-pointer ${
                    notifFilter === status 
                      ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/40' 
                      : 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {status || 'All'}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            {notifications.length === 0 ? (
              <div className="text-center py-12 text-[var(--text-muted)] text-xs">
                No active notifications in this category.
              </div>
            ) : (
              notifications.map((notif) => (
                <div key={notif.id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-start gap-4">
                  <div className="flex gap-3">
                    <span className="mt-0.5 shrink-0">
                      {notif.severity === 'Critical' || notif.severity === 'Emergency' ? (
                        <AlertTriangle className="text-[var(--state-error)]" size={16} />
                      ) : notif.severity === 'Warning' ? (
                        <AlertCircle className="text-[var(--state-warning)]" size={16} />
                      ) : (
                        <Info className="text-[var(--state-info)]" size={16} />
                      )}
                    </span>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-[var(--text-primary)]">{notif.source}</span>
                        <span className="text-[10px] text-[var(--text-muted)] font-mono">{new Date(notif.created_at).toLocaleString()}</span>
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] mt-1">{notif.message}</p>
                    </div>
                  </div>

                  <div className="flex gap-2.5 text-[11px] font-semibold shrink-0">
                    {notif.status === 'Unread' && (
                      <button onClick={() => updateNotifStatus(notif.id, 'Read')} className="text-[var(--primary-purple)] hover:underline cursor-pointer">
                        Mark Read
                      </button>
                    )}
                    {notif.status !== 'Pinned' && (
                      <button onClick={() => updateNotifStatus(notif.id, 'Pinned')} className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] cursor-pointer">
                        Pin
                      </button>
                    )}
                    {notif.status !== 'Resolved' && (
                      <button onClick={() => updateNotifStatus(notif.id, 'Resolved')} className="text-[var(--state-success)] hover:underline cursor-pointer">
                        Resolve
                      </button>
                    )}
                    {notif.status !== 'Archived' && (
                      <button onClick={() => updateNotifStatus(notif.id, 'Archived')} className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer">
                        Archive
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Tab D: Agent Performance */}
      {activeTab === 'performance' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">AI Agent Leaderboard & Health Indices</h3>
            <p className="text-xs text-[var(--text-secondary)]">Response latencies and execution speed stats for all active models.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {performance.map((agent) => (
              <div key={agent.id} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h4 className="font-bold text-[var(--text-primary)] text-sm">{agent.agent_name}</h4>
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                    agent.status === 'Running' ? 'bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]' : 'bg-[var(--state-success-bg)] text-[var(--state-success)]'
                  }`}>
                    {agent.status}
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2 text-center text-xs">
                  <div className="bg-[var(--bg-card)] border border-[var(--border-app)] p-2.5 rounded-lg">
                    <span className="text-[10px] text-[var(--text-muted)] block uppercase font-bold">Health</span>
                    <strong className="text-[var(--state-success)] font-mono font-black text-sm">{agent.health}%</strong>
                  </div>
                  <div className="bg-[var(--bg-card)] border border-[var(--border-app)] p-2.5 rounded-lg">
                    <span className="text-[10px] text-[var(--text-muted)] block uppercase font-bold">Avg Response</span>
                    <strong className="text-[var(--text-primary)] font-mono font-black text-sm">{agent.average_response.toFixed(2)}s</strong>
                  </div>
                  <div className="bg-[var(--bg-card)] border border-[var(--border-app)] p-2.5 rounded-lg">
                    <span className="text-[10px] text-[var(--text-muted)] block uppercase font-bold">Tasks Done</span>
                    <strong className="text-[var(--state-info)] font-mono font-black text-sm">{agent.tasks_completed}</strong>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab E: System Health Observability */}
      {activeTab === 'health' && health && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="glass-card p-6 space-y-6 lg:col-span-2">
            <h3 className="font-bold text-sm text-[var(--text-primary)]">System Diagnostics Panel</h3>
            
            <div className="grid grid-cols-3 gap-4 text-center">
              <div className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                <span className="text-[11px] font-bold uppercase text-[var(--text-muted)] block">CPU Load</span>
                <strong className="text-2xl font-black font-mono text-[var(--text-primary)] block mt-1.5">{health.cpu_utilization}%</strong>
              </div>
              <div className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                <span className="text-[11px] font-bold uppercase text-[var(--text-muted)] block">RAM Usage</span>
                <strong className="text-2xl font-black font-mono text-[var(--text-primary)] block mt-1.5">{health.memory_utilization}%</strong>
              </div>
              <div className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                <span className="text-[11px] font-bold uppercase text-[var(--text-muted)] block">Disk Space</span>
                <strong className="text-2xl font-black font-mono text-[var(--text-primary)] block mt-1.5">{health.disk_utilization}%</strong>
              </div>
            </div>

            <div className="space-y-3 text-xs">
              <h4 className="font-bold text-[var(--text-secondary)] uppercase tracking-wider">WebSocket Gateway Telemetry</h4>
              <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between">
                <span className="text-[var(--text-secondary)]">WS Connection Manager status:</span>
                <span className="text-[var(--state-success)] font-bold">Online / Listening</span>
              </div>
              <div className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between">
                <span className="text-[var(--text-secondary)]">Database Server status:</span>
                <span className="text-[var(--state-success)] font-bold">Optimal (latency: {health.api_response_time_ms}ms)</span>
              </div>
            </div>
          </div>

          <div className="glass-card p-6 space-y-4">
            <h3 className="font-bold text-[var(--text-primary)] text-sm">Error & Diagnostic Logs</h3>
            <div className="space-y-3 max-h-[250px] overflow-y-auto pr-1">
              {health.observability?.error_dashboard?.map((err: any, idx: number) => (
                <div key={idx} className="p-3 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] rounded-xl text-xs">
                  <div className="flex justify-between text-[var(--text-muted)]">
                    <span className="font-bold text-[var(--state-error)]">{err.error_type}</span>
                    <span className="font-mono">{new Date(err.timestamp).toLocaleTimeString()}</span>
                  </div>
                  <p className="text-[var(--text-primary)] mt-1">{err.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab F: Traceable Audit Trail */}
      {activeTab === 'audit' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Central Traceability Audit Trail</h3>
            <p className="text-xs text-[var(--text-secondary)]">Every decision made by AI is stored and audited to ensure compliance.</p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-[var(--border-app)]">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)]">
                <tr className="text-[var(--text-secondary)] font-bold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Timestamp</th>
                  <th className="py-3.5 px-4">Actor / Agent</th>
                  <th className="py-3.5 px-4">Action</th>
                  <th className="py-3.5 px-4">Reasoning Summary</th>
                  <th className="py-3.5 px-4 text-right">Confidence</th>
                  <th className="py-3.5 px-4 text-right">Speed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] bg-[var(--bg-card)]">
                {audit.map((row) => (
                  <tr key={row.id} className="hover:bg-[var(--bg-table-row-hover)]">
                    <td className="py-3.5 px-4 text-[var(--text-secondary)] font-mono">{new Date(row.created_at).toLocaleString()}</td>
                    <td className="py-3.5 px-4 text-[var(--text-primary)] font-bold">{row.performed_by}</td>
                    <td className="py-3.5 px-4 text-[var(--primary-purple)] font-semibold">{row.action}</td>
                    <td className="py-3.5 px-4 text-[var(--text-secondary)] max-w-xs truncate" title={row.reason}>{row.reason}</td>
                    <td className="py-3.5 px-4 text-right text-[var(--state-success)] font-mono font-bold">{row.confidence}%</td>
                    <td className="py-3.5 px-4 text-right text-[var(--text-secondary)] font-mono">{row.execution_time.toFixed(2)}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab G: Global Search */}
      {activeTab === 'search' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Enterprise Search Engine</h3>
            <p className="text-xs text-[var(--text-secondary)]">Full-text query across products, suppliers, predictions, batches, and decisions.</p>
          </div>

          <form onSubmit={handleSearch} className="flex gap-2">
            <input
              type="text"
              placeholder="Search products, suppliers, predictions..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-4 py-2 text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] outline-none focus:border-[var(--border-focus)] text-xs"
            />
            <button
              type="submit"
              disabled={searching}
              className="px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold cursor-pointer flex items-center gap-1.5"
            >
              <Search size={14} />
              Search
            </button>
          </form>

          {searchResults.length > 0 && (
            <div className="space-y-3">
              {searchResults.map((res, idx) => (
                <div key={idx} className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-center text-xs">
                  <div>
                    <span className="px-2.5 py-0.5 rounded-full bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-bold text-[10px] uppercase">
                      {res.entity_type}
                    </span>
                    <p className="text-[var(--text-primary)] font-semibold mt-2">{res.search_text}</p>
                  </div>
                  {res.entity_type === 'Decision' && (
                    <button
                      onClick={async () => {
                        try {
                          const exp = await api.assistant.explainDecision(res.entity_id);
                          setExplainDecision(exp);
                        } catch (err) {
                          alert("Failed to load explainability audit: " + err);
                        }
                      }}
                      className="text-[var(--primary-purple)] hover:underline font-bold cursor-pointer shrink-0"
                    >
                      Audit Why
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab H: Knowledge Graph */}
      {activeTab === 'graph' && graph && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Logistical Entity Knowledge Graph</h3>
            <p className="text-xs text-[var(--text-secondary)]">Trace Supplier &rarr; Product &rarr; Batch &rarr; Rack mappings.</p>
          </div>

          <div className="border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl p-6 max-h-[400px] overflow-y-auto space-y-4">
            <h4 className="text-xs font-bold text-[var(--text-secondary)] uppercase tracking-wider">Entity Network Model</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2 text-xs">
                <h5 className="text-[var(--text-secondary)] font-bold border-b border-[var(--border-app)] pb-1.5">Nodes</h5>
                <div className="max-h-[250px] overflow-y-auto space-y-1.5 pr-1">
                  {graph.nodes.map((n: any) => (
                    <div key={n.id} className="flex justify-between items-center p-2.5 bg-[var(--bg-card)] border border-[var(--border-app)] rounded-lg">
                      <span className="font-bold text-[var(--text-primary)]">{n.label}</span>
                      <span className="text-[10px] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] px-2 py-0.5 rounded-full uppercase font-bold">{n.type}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <h5 className="text-[var(--text-secondary)] font-bold border-b border-[var(--border-app)] pb-1.5">Logistical Relationships</h5>
                <div className="max-h-[250px] overflow-y-auto space-y-1.5 pr-1">
                  {graph.edges.map((e: any, idx: number) => (
                    <div key={idx} className="p-2.5 bg-[var(--bg-card)] border border-[var(--border-app)] rounded-lg flex justify-between items-center">
                      <span className="text-[var(--text-primary)] truncate max-w-[120px] font-medium">{e.source.split('_')[0]} #{e.source.split('_')[1]}</span>
                      <span className="text-[var(--primary-purple)] font-bold text-[10px] uppercase">-{e.type}-&gt;</span>
                      <span className="text-[var(--text-primary)] truncate max-w-[120px] font-medium">{e.target.split('_')[0]} #{e.target.split('_')[1]}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab I: Platform Readiness */}
      {activeTab === 'readiness' && readiness && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">NSX Platform Compliance & Readiness</h3>
            <p className="text-xs text-[var(--text-secondary)]">Continuous rating check mapping backend modules, database indexes, and testing compliance.</p>
          </div>

          <div className="flex flex-col items-center justify-center py-6 border-b border-[var(--border-subtle)]">
            <h4 className="text-xs text-[var(--text-secondary)] uppercase tracking-widest font-bold">Overall Compliance Score</h4>
            <h2 className="text-5xl font-black text-[var(--primary-purple)] font-mono mt-2">{readiness.overall_score}%</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 text-xs">
            {[
              { label: 'Backend API Layer', score: readiness.backend_score },
              { label: 'Frontend Controls', score: readiness.frontend_score },
              { label: 'Database Relations', score: readiness.database_score },
              { label: 'AI Intelligence Layers', score: readiness.ai_score },
              { label: 'Security & Compliance', score: readiness.security_score },
              { label: 'Performance Execution', score: readiness.performance_score },
              { label: 'Documentation Index', score: readiness.documentation_score },
              { label: 'Tests Suite Coverage', score: readiness.testing_score },
              { label: 'Hardware Integration', score: readiness.deployment_score }
            ].map((item, idx) => (
              <div key={idx} className="p-3.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-center">
                <span className="text-[var(--text-secondary)] font-medium">{item.label}</span>
                <strong className="text-[var(--text-primary)] font-mono font-bold">{item.score}%</strong>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab J: Data Quality Center */}
      {activeTab === 'quality' && quality && (
        <div className="glass-card p-6 space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="font-bold text-sm text-[var(--text-primary)]">Database Data Quality Check</h3>
              <p className="text-xs text-[var(--text-secondary)]">Scans duplicate items, broken constraints, and orphan records.</p>
            </div>
            <div className="text-right">
              <span className="text-[10px] text-[var(--text-muted)] uppercase font-bold block">Integrity Score</span>
              <strong className="text-xl text-[var(--state-success)] font-mono font-black block">{quality.integrity_score}%</strong>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl space-y-3">
              <h4 className="font-bold text-[var(--text-primary)] uppercase tracking-wider">Detected Anomaly Logs</h4>
              <div className="space-y-2">
                {JSON.parse(quality.db_issues).map((issue: string, idx: number) => (
                  <div key={idx} className="flex gap-2 text-[var(--text-secondary)]">
                    <span className="text-[var(--primary-purple)] font-bold">•</span>
                    <span>{issue}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-4 bg-[var(--primary-purple-subtle)] border border-[var(--primary-purple)]/25 rounded-xl space-y-3">
              <h4 className="font-bold text-[var(--primary-purple)] uppercase tracking-wider">AI Repair Recommendations</h4>
              <div className="space-y-2">
                {JSON.parse(quality.repair_recommendations).map((rec: string, idx: number) => (
                  <div key={idx} className="flex gap-2 text-[var(--text-primary)]">
                    <span className="font-bold text-[var(--primary-purple)]">•</span>
                    <span>{rec}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab K: Single Chronological Activity Feed */}
      {activeTab === 'activity' && (
        <div className="glass-card p-6 space-y-6">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Single Chronological Activity Stream</h3>
            <p className="text-xs text-[var(--text-secondary)]">Direct event pipeline reflecting rfid, vision, predictions, decisions, and warnings.</p>
          </div>

          <div className="space-y-3">
            {activity.map((item, idx) => (
              <div key={idx} className="p-4 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex justify-between items-start text-xs hover:border-[var(--primary-purple)]/40 transition-all">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded-full bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] font-bold text-[10px] uppercase">
                      {item.event_type}
                    </span>
                    <span className="text-[11px] text-[var(--text-muted)]">Source: {item.source}</span>
                  </div>
                  <p className="text-[var(--text-primary)] font-semibold">{item.description}</p>
                </div>
                
                <span className="text-[11px] font-mono text-[var(--text-muted)] whitespace-nowrap pl-4">
                  {new Date(item.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Explainability Audit Modal */}
      {explainDecision && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fade-in">
          <div className="glass-card p-6 border border-[var(--border-app)] bg-[var(--bg-modal)] rounded-2xl max-w-md w-full space-y-4 shadow-2xl">
            <h3 className="font-bold text-[var(--text-primary)] text-base">Decision Explainability Audit</h3>
            
            <div className="space-y-3 text-xs">
              <div className="bg-[var(--bg-surface-elevated)] p-3.5 rounded-xl border border-[var(--border-app)]">
                <span className="text-[var(--text-muted)] block font-bold uppercase text-[10px]">AI Recommended Action</span>
                <span className="text-[var(--text-primary)] font-bold block mt-1">{explainDecision.why}</span>
              </div>

              <div>
                <span className="text-[var(--text-secondary)] font-bold">Historical Evidence Considered</span>
                <p className="text-[var(--text-primary)] mt-1">{explainDecision.historical_evidence}</p>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2">
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[10px] uppercase font-bold block">AI Engine Used</span>
                  <span className="text-[var(--text-primary)] font-bold mt-1 block">{explainDecision.models_used}</span>
                </div>
                <div className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl">
                  <span className="text-[var(--text-muted)] text-[10px] uppercase font-bold block">Confidence Score</span>
                  <span className="text-[var(--state-success)] font-mono font-bold mt-1 block">{explainDecision.confidence}%</span>
                </div>
              </div>

              <div>
                <span className="text-[var(--text-secondary)] font-bold block">Expected Business Impact</span>
                <span className="text-[var(--primary-purple)] font-bold block mt-1">{explainDecision.expected_impact}</span>
              </div>
            </div>

            <button
              onClick={() => setExplainDecision(null)}
              className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 text-white font-bold rounded-xl text-xs cursor-pointer mt-4"
            >
              Close Audit
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
