'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  Brain, Target, ListChecks, GitFork, Activity,
  RefreshCw, ChevronRight, ChevronDown, Zap, Clock,
  AlertTriangle, CheckCircle, Info, BarChart3, Users,
  Wrench, Send, Loader2, ArrowRight, CircleDot,
  GitBranch, Layers, Shield, TrendingUp, Package,
  Eye, Cpu, DollarSign, ShoppingCart, Radio, Lock, Play
} from 'lucide-react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ─── Types ───────────────────────────────────────────────────────────────────

interface Task {
  task_id: string;
  title: string;
  description?: string;
  priority: string;
  execution_mode: string;
  order_index: number;
  dependencies: string[];
  assigned_agent?: string;
  assigned_tool?: string;
  required_agent_capability?: string;
  required_tool_capability?: string;
  estimated_duration_seconds: number;
  parallel_group?: string;
  condition?: string;
  status: string;
}

interface PlanResponse {
  plan_id: string;
  goal_id: string;
  goal_text: string;
  category: string;
  priority: string;
  business_value: string;
  urgency_hours: number;
  risk_level: string;
  expected_outcome: string;
  confidence: number;
  total_tasks: number;
  estimated_total_seconds: number;
  validation: { passed: boolean; issues: any[]; warnings: any[]; };
  tasks: Task[];
  graph: { nodes: any[]; edges: any[]; };
  timeline: any[];
}

interface PlannerStatus {
  status: string;
  version: string;
  subsystems: Record<string, any>;
  plans_in_memory: number;
  goals_processed: number;
}

// ─── Constants ───────────────────────────────────────────────────────────────

const CATEGORY_ICONS: Record<string, any> = {
  inventory: Package, finance: DollarSign, vision: Eye,
  supply_chain: ShoppingCart, promotion: TrendingUp,
  iot: Radio, security: Lock, business_intelligence: BarChart3,
  multi_domain: Layers, unknown: CircleDot,
};

const MODE_COLORS: Record<string, string> = {
  sequential: '#6366f1', parallel: '#22c55e',
  conditional: '#f59e0b', dependent: '#a855f7',
};

const PRIORITY_COLORS: Record<string, string> = {
  critical: '#ef4444', high: '#f97316', medium: '#6366f1', low: '#6b7280',
};

const RISK_COLORS: Record<string, string> = {
  high: '#ef4444', medium: '#f59e0b', low: '#22c55e',
};

const EXAMPLE_GOALS = [
  'Reduce expiry', 'Increase profit', 'Transfer inventory',
  'Optimize warehouse', 'Reduce procurement cost', 'Prepare board meeting',
];

// ─── Helpers ─────────────────────────────────────────────────────────────────

function fmtDuration(s: number) {
  if (s < 60) return `${s}s`;
  if (s < 3600) return `${Math.round(s / 60)}m`;
  return `${(s / 3600).toFixed(1)}h`;
}

function Badge({ label, color }: { label: string; color?: string }) {
  return (
    <span
      className="px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wide"
      style={{ background: (color || '#6366f1') + '22', color: color || '#6366f1', border: `1px solid ${color || '#6366f1'}44` }}
    >
      {label}
    </span>
  );
}

function ModeBadge({ mode }: { mode: string }) {
  const icons: Record<string, string> = { sequential: '→', parallel: '∥', conditional: '?', dependent: '⤵' };
  return <Badge label={`${icons[mode] || '→'} ${mode}`} color={MODE_COLORS[mode]} />;
}

// ─── Dependency Graph Renderer (SVG) ─────────────────────────────────────────

function DependencyGraphView({ tasks, graph }: { tasks: Task[]; graph: any }) {
  if (!tasks.length) return (
    <div className="flex items-center justify-center h-64 text-[var(--text-muted)] text-sm">
      No plan loaded. Submit a goal to see the dependency graph.
    </div>
  );

  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];

  // Simple layout: columns by order_index
  const cols: Record<number, string[]> = {};
  tasks.forEach(t => {
    const col = t.order_index;
    if (!cols[col]) cols[col] = [];
    cols[col].push(t.task_id);
  });

  const taskMap: Record<string, Task> = {};
  tasks.forEach(t => taskMap[t.task_id] = t);

  const colKeys = Object.keys(cols).map(Number).sort((a, b) => a - b);
  const nodePos: Record<string, { x: number; y: number }> = {};
  const W = 180, H = 64, GAP_X = 220, GAP_Y = 90;
  const PAD = 40;

  colKeys.forEach((col, ci) => {
    cols[col].forEach((tid, ri) => {
      nodePos[tid] = { x: PAD + ci * GAP_X, y: PAD + ri * GAP_Y };
    });
  });

  const svgW = PAD * 2 + colKeys.length * GAP_X;
  const svgH = PAD * 2 + Math.max(...Object.values(cols).map(c => c.length)) * GAP_Y;

  return (
    <div className="overflow-auto rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)]">
      <svg width={svgW} height={Math.max(svgH, 200)} className="block">
        <defs>
          {Object.entries(MODE_COLORS).map(([mode, color]) => (
            <marker
              key={mode}
              id={`arrow-${mode}`}
              markerWidth="8" markerHeight="8"
              refX="6" refY="3" orient="auto"
            >
              <path d="M0,0 L0,6 L8,3 z" fill={color} />
            </marker>
          ))}
        </defs>

        {/* Edges */}
        {edges.map((edge: any, i: number) => {
          const from = nodePos[edge.from];
          const to = nodePos[edge.to];
          if (!from || !to) return null;
          const color = MODE_COLORS[edge.type] || '#6b7280';
          const x1 = from.x + W;
          const y1 = from.y + H / 2;
          const x2 = to.x;
          const y2 = to.y + H / 2;
          const cx = (x1 + x2) / 2;
          return (
            <path
              key={i}
              d={`M ${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2} ${y2}`}
              fill="none"
              stroke={color}
              strokeWidth="1.5"
              strokeOpacity="0.7"
              markerEnd={`url(#arrow-${edge.type})`}
            />
          );
        })}

        {/* Nodes */}
        {tasks.map(task => {
          const pos = nodePos[task.task_id];
          if (!pos) return null;
          const color = MODE_COLORS[task.execution_mode] || '#6366f1';
          return (
            <g key={task.task_id} transform={`translate(${pos.x},${pos.y})`}>
              <rect
                width={W} height={H}
                rx="8" ry="8"
                fill={color + '15'}
                stroke={color}
                strokeWidth="1.5"
              />
              <text
                x={W / 2} y={20}
                textAnchor="middle"
                fill="var(--text-primary)"
                fontSize="10"
                fontWeight="600"
                className="font-sans"
              >
                {task.title.length > 22 ? task.title.slice(0, 22) + '…' : task.title}
              </text>
              <text x={W / 2} y={36} textAnchor="middle" fill={color} fontSize="9">
                {task.execution_mode}
              </text>
              <text x={W / 2} y={52} textAnchor="middle" fill="var(--text-secondary)" fontSize="9">
                {task.assigned_agent || task.required_agent_capability || '—'}
              </text>
            </g>
          );
        })}
      </svg>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 px-4 py-3 border-t border-[var(--border-app)] bg-[var(--bg-card)]">
        {Object.entries(MODE_COLORS).map(([mode, color]) => (
          <div key={mode} className="flex items-center gap-1.5 text-xs text-[var(--text-secondary)]">
            <div className="w-3 h-3 rounded-sm" style={{ background: color }} />
            <span className="capitalize">{mode}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Timeline View ────────────────────────────────────────────────────────────

function TimelineView({ timeline, totalSeconds }: { timeline: any[]; totalSeconds: number }) {
  if (!timeline.length) return (
    <div className="flex items-center justify-center h-32 text-[var(--text-muted)] text-sm">No timeline data.</div>
  );

  const maxEnd = Math.max(...timeline.map(t => t.end_seconds), 1);

  return (
    <div className="space-y-2">
      {timeline.map((item, i) => {
        const left = (item.start_seconds / maxEnd) * 100;
        const width = Math.max(((item.end_seconds - item.start_seconds) / maxEnd) * 100, 1);
        const color = MODE_COLORS[item.execution_mode] || '#6366f1';

        return (
          <div key={i} className="flex items-center gap-3">
            <div className="w-36 text-xs text-[var(--text-secondary)] truncate shrink-0 text-right">
              {item.title}
            </div>
            <div className="flex-1 h-7 relative bg-[var(--bg-surface-elevated)] border border-[var(--border-subtle)] rounded">
              <div
                className="absolute top-0 h-full rounded flex items-center justify-center text-xs font-medium transition-all"
                style={{ left: `${left}%`, width: `${width}%`, background: color + '28', border: `1px solid ${color}88`, color }}
              >
                {fmtDuration(item.end_seconds - item.start_seconds)}
              </div>
            </div>
            <div className="w-16 text-xs text-[var(--text-muted)] shrink-0">
              {fmtDuration(item.end_seconds)}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function ExecutiveBrainPage() {
  const [activeTab, setActiveTab] = useState<'goals' | 'plan' | 'tasks' | 'graph' | 'execution' | 'reflection' | 'learning' | 'collaboration' | 'governance' | 'autonomous' | 'certification' | 'status'>('goals');
  const [executionId, setExecutionId] = useState<string | null>(null);
  const [executionData, setExecutionData] = useState<any>(null);
  const [reflectionData, setReflectionData] = useState<any>(null);
  const [learningData, setLearningData] = useState<any>(null);
  const [collaborationData, setCollaborationData] = useState<any>(null);
  const [governanceData, setGovernanceData] = useState<any>(null);
  const [autonomousData, setAutonomousData] = useState<any>(null);
  const [certificationData, setCertificationData] = useState<any>(null);
  const [isExecuting, setIsExecuting] = useState(false);
  const [isReflecting, setIsReflecting] = useState(false);
  const [isLearning, setIsLearning] = useState(false);
  const [isCollaborating, setIsCollaborating] = useState(false);
  const [goalText, setGoalText] = useState('');
  const [loading, setLoading] = useState(false);
  const [statusLoading, setStatusLoading] = useState(false);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [plannerStatus, setPlannerStatus] = useState<PlannerStatus | null>(null);
  const [history, setHistory] = useState<PlanResponse[]>([]);
  const [error, setError] = useState<string | null>(null);

  const executePlan = async () => {
    if (!plan) return;
    setIsExecuting(true);
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(plan)
      });
      const data = await res.json();
      if (res.ok) {
        setExecutionId(data.execution_id);
        setActiveTab('execution');
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsExecuting(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'execution' && executionId) {
      const interval = setInterval(async () => {
        try {
          const res = await fetch(`${API}/api/v1/executive-brain/execution/${executionId}`);
          if (res.ok) {
            const data = await res.json();
            setExecutionData(data);
          }
        } catch (e) {}
      }, 1000);
      return () => clearInterval(interval);
    }
  }, [activeTab, executionId]);

  const triggerReflection = async () => {
    if (!executionId) return;
    setIsReflecting(true);
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/reflect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ execution_id: executionId })
      });
      if (res.ok) {
        fetchReflection();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsReflecting(false);
    }
  };

  const fetchReflection = useCallback(async () => {
    if (!executionId) return;
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/reflection/${executionId}`);
      if (res.ok) {
        setReflectionData(await res.json());
      }
    } catch (e) {
      console.error(e);
    }
  }, [executionId]);

  const triggerLearning = async () => {
    if (!executionId) return;
    setIsLearning(true);
    try {
      const res = await fetch(`${API}/api/v1/learning/learn`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ execution_id: executionId })
      });
      if (res.ok) {
        fetchLearning();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsLearning(false);
    }
  };

  const fetchLearning = useCallback(async () => {
    try {
      const [expRes, polRes, perfRes, knowRes] = await Promise.all([
        fetch(`${API}/api/v1/learning/experiences`),
        fetch(`${API}/api/v1/learning/policies`),
        fetch(`${API}/api/v1/learning/performance`),
        fetch(`${API}/api/v1/learning/knowledge`)
      ]);
      setLearningData({
        experiences: expRes.ok ? await expRes.json() : [],
        policies: polRes.ok ? await polRes.json() : [],
        performance: perfRes.ok ? await perfRes.json() : { agents: [], tools: [] },
        knowledge: knowRes.ok ? await knowRes.json() : []
      });
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'reflection' && executionId) {
      fetchReflection();
    }
  }, [activeTab, executionId, fetchReflection]);

  useEffect(() => {
    if (activeTab === 'learning') {
      fetchLearning();
    }
  }, [activeTab, fetchLearning]);

  const fetchCollaboration = useCallback(async () => {
    try {
      const [trustRes, historyRes] = await Promise.all([
        fetch(`${API}/api/v1/executive-brain/trust`),
        fetch(`${API}/api/v1/executive-brain/collaboration/history`)
      ]);
      setCollaborationData({
        trust: trustRes.ok ? await trustRes.json() : [],
        history: historyRes.ok ? await historyRes.json() : []
      });
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'collaboration') {
      fetchCollaboration();
    }
  }, [activeTab, fetchCollaboration]);

  const fetchGovernance = useCallback(async () => {
    try {
      const [policiesRes, statusRes, auditRes] = await Promise.all([
        fetch(`${API}/api/v1/executive-brain/governance/policies`),
        fetch(`${API}/api/v1/executive-brain/governance/status`),
        fetch(`${API}/api/v1/executive-brain/governance/audit`)
      ]);
      setGovernanceData({
        policies: policiesRes.ok ? await policiesRes.json() : [],
        approvals: statusRes.ok ? await statusRes.json() : [],
        audit: auditRes.ok ? await auditRes.json() : []
      });
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'governance') {
      fetchGovernance();
    }
  }, [activeTab, fetchGovernance]);

  const fetchAutonomous = useCallback(async () => {
    try {
      const [flagsRes, historyRes, statusRes] = await Promise.all([
        fetch(`${API}/api/v1/executive-brain/autonomous/feature-flags`),
        fetch(`${API}/api/v1/executive-brain/autonomous/history`),
        fetch(`${API}/api/v1/executive-brain/autonomous/status`)
      ]);
      setAutonomousData({
        flags: flagsRes.ok ? await flagsRes.json() : {},
        history: historyRes.ok ? await historyRes.json() : [],
        active: statusRes.ok ? await statusRes.json() : []
      });
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'autonomous') {
      fetchAutonomous();
    }
  }, [activeTab, fetchAutonomous]);

  const fetchCertification = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/certification/status`);
      if (res.ok) setCertificationData(await res.json());
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'certification') {
      fetchCertification();
    }
  }, [activeTab, fetchCertification]);

  // Load planner status
  const fetchStatus = useCallback(async () => {
    setStatusLoading(true);
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/planner/status`);
      if (res.ok) setPlannerStatus(await res.json());
    } catch {}
    setStatusLoading(false);
  }, []);

  useEffect(() => { fetchStatus(); }, [fetchStatus]);

  const submitGoal = async () => {
    if (!goalText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API}/api/v1/executive-brain/plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ goal_text: goalText.trim(), requested_by: 'dashboard' }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Planning failed');
      }
      const data: PlanResponse = await res.json();
      setPlan(data);
      setHistory(h => [data, ...h].slice(0, 10));
      setActiveTab('plan');
    } catch (e: any) {
      setError(e.message);
    }
    setLoading(false);
  };

  const CategoryIcon = plan ? (CATEGORY_ICONS[plan.category] || Brain) : Brain;

  return (
    <div className="flex flex-col h-full bg-[var(--bg-app)] text-[var(--text-primary)]">
      {/* Header */}
      <div className="border-b border-[var(--border-app)] bg-[var(--bg-card)] px-6 py-4 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] border border-[var(--border-app)]">
              <Brain size={20} className="text-[var(--primary-purple)]" />
            </div>
            <div>
              <h1 className="font-bold text-lg tracking-tight text-[var(--text-primary)]">Executive Brain</h1>
              <p className="text-xs text-[var(--text-secondary)]">v2.0 Sprint 2 — Planning Engine</p>
            </div>
          </div>
          <button
            onClick={fetchStatus}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs text-[var(--text-secondary)] bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] transition cursor-pointer"
          >
            <RefreshCw size={12} className={statusLoading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-[var(--border-app)] bg-[var(--bg-card)] shrink-0">
        <div className="flex overflow-x-auto no-scrollbar px-4">
          {([
            { key: 'goals', icon: Target, label: 'Goals' },
            { key: 'plan', icon: ListChecks, label: 'Execution Plan' },
            { key: 'tasks', icon: CheckCircle, label: 'Task Queue' },
            { key: 'graph', icon: GitFork, label: 'Dependency Graph' },
            { key: 'execution', icon: Zap, label: 'Live Execution' },
            { key: 'reflection', icon: Shield, label: 'Reflection' },
            { key: 'learning', icon: Brain, label: 'Learning Engine' },
            { key: 'collaboration', icon: Users, label: 'Collaboration Network' },
            { key: 'governance', icon: Lock, label: 'Governance & Approvals' },
            { key: 'autonomous', icon: Play, label: 'Autonomous Operations' },
            { key: 'certification', icon: Shield, label: 'Health & Certification' },
            { key: 'status', icon: Activity, label: 'Planner Status' },
          ] as const).map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-all whitespace-nowrap shrink-0 cursor-pointer ${
                activeTab === tab.key
                  ? 'border-[var(--primary-purple)] text-[var(--primary-purple)]'
                  : 'border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              <tab.icon size={14} />
              {tab.label}
              {tab.key === 'tasks' && plan && (
                <span className="ml-1 px-1.5 py-0.5 rounded-full text-xs bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]">
                  {plan.total_tasks}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">

        {/* ── GOALS TAB ──────────────────────────────────────────────── */}
        {activeTab === 'goals' && (
          <div className="max-w-3xl mx-auto space-y-6">
            {/* Goal Input */}
            <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-6">
              <h2 className="font-semibold text-[var(--text-primary)] mb-1 flex items-center gap-2">
                <Target size={16} className="text-[var(--primary-purple)]" />
                Submit a Business Goal
              </h2>
              <p className="text-xs text-[var(--text-secondary)] mb-4">
                The Executive Brain will classify, plan, assign agents and tools, and validate the plan.
              </p>

              <div className="relative">
                <textarea
                  value={goalText}
                  onChange={e => setGoalText(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) submitGoal(); }}
                  rows={3}
                  placeholder="e.g. Reduce expiry losses across all perishable categories"
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-4 py-3 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] resize-none"
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 mt-3">
                <div className="flex flex-wrap gap-2">
                  {EXAMPLE_GOALS.map(eg => (
                    <button
                      key={eg}
                      onClick={() => setGoalText(eg)}
                      className="px-2.5 py-1 rounded-lg text-xs border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] transition cursor-pointer"
                    >
                      {eg}
                    </button>
                  ))}
                </div>
                <button
                  onClick={submitGoal}
                  disabled={loading || !goalText.trim()}
                  className="flex items-center gap-2 px-5 py-2 rounded-xl bg-[var(--btn-primary)] text-white text-sm font-medium hover:bg-[var(--btn-primary-hover)] disabled:opacity-50 disabled:cursor-not-allowed transition cursor-pointer"
                >
                  {loading ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
                  {loading ? 'Planning…' : 'Generate Plan'}
                </button>
              </div>

              {error && (
                <div className="mt-3 p-3 rounded-lg bg-[var(--state-error-bg)] border border-[var(--state-error-border)] text-[var(--state-error)] text-sm flex items-center gap-2">
                  <AlertTriangle size={14} />
                  {error}
                </div>
              )}
            </div>

            {/* Goal History */}
            {history.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-[var(--text-secondary)] mb-3 flex items-center gap-2">
                  <Clock size={14} />
                  Recent Goals
                </h3>
                <div className="space-y-2">
                  {history.map((h, i) => {
                    const CatIcon = CATEGORY_ICONS[h.category] || Brain;
                    return (
                      <button
                        key={i}
                        onClick={() => { setPlan(h); setActiveTab('plan'); }}
                        className="w-full text-left p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] hover:bg-[var(--bg-hover)] transition group cursor-pointer"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex items-center gap-3 min-w-0">
                            <CatIcon size={14} className="text-[var(--primary-purple)] shrink-0" />
                            <div className="min-w-0">
                              <p className="text-sm text-[var(--text-primary)] font-medium truncate">{h.goal_text}</p>
                              <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                                {h.total_tasks} tasks · est. {fmtDuration(h.estimated_total_seconds)}
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            <Badge label={h.category.replace('_', ' ')} color="#6366f1" />
                            <Badge label={h.priority} color={PRIORITY_COLORS[h.priority]} />
                            <ChevronRight size={14} className="text-[var(--text-muted)] group-hover:text-[var(--text-primary)] transition" />
                          </div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── PLAN TAB ───────────────────────────────────────────────── */}
        {activeTab === 'plan' && (
          <div className="space-y-5">
            {!plan ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Brain size={40} className="opacity-40" />
                <p>No plan generated yet. Submit a goal in the Goals tab.</p>
              </div>
            ) : (
              <>
                {/* Goal metadata card */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <div className="flex items-start justify-between gap-4 flex-wrap">
                    <div className="flex items-center gap-3">
                      <div className="p-2.5 rounded-xl bg-[var(--primary-purple-subtle)] border border-[var(--border-app)]">
                        <CategoryIcon size={18} className="text-[var(--primary-purple)]" />
                      </div>
                      <div>
                        <h2 className="font-bold text-[var(--text-primary)] text-base">{plan.goal_text}</h2>
                        <p className="text-xs text-[var(--text-secondary)] mt-0.5">Plan ID: {plan.plan_id.slice(0, 8)}…</p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge label={plan.category.replace('_', ' ')} color="#6366f1" />
                      <Badge label={plan.priority} color={PRIORITY_COLORS[plan.priority]} />
                      <Badge label={`Risk: ${plan.risk_level}`} color={RISK_COLORS[plan.risk_level]} />
                      {plan.validation.passed
                        ? <Badge label="✓ Valid" color="#22c55e" />
                        : <Badge label="⚠ Issues" color="#ef4444" />}
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3">
                    {[
                      { label: 'Tasks', value: plan.total_tasks, icon: ListChecks },
                      { label: 'Est. Duration', value: fmtDuration(plan.estimated_total_seconds), icon: Clock },
                      { label: 'Urgency', value: `${plan.urgency_hours}h`, icon: Zap },
                      { label: 'Business Value', value: plan.business_value.toUpperCase(), icon: TrendingUp },
                    ].map(m => (
                      <div key={m.label} className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 border border-[var(--border-app)]">
                        <div className="flex items-center gap-2 mb-1">
                          <m.icon size={12} className="text-[var(--primary-purple)]" />
                          <span className="text-xs text-[var(--text-secondary)]">{m.label}</span>
                        </div>
                        <p className="text-sm font-bold text-[var(--text-primary)]">{m.value}</p>
                      </div>
                    ))}
                  </div>

                  <div className="mt-3 p-3 rounded-xl bg-[var(--primary-purple-subtle)] border border-[var(--border-app)]">
                    <p className="text-xs text-[var(--text-secondary)]"><span className="text-[var(--primary-purple)] font-semibold">Expected Outcome: </span>{plan.expected_outcome}</p>
                  </div>

                  {plan.validation.warnings.length > 0 && (
                    <div className="mt-3 space-y-1">
                      {plan.validation.warnings.map((w: any, i: number) => (
                        <div key={i} className="p-2.5 rounded-lg bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] text-[var(--state-warning)] text-xs flex items-start gap-2">
                          <AlertTriangle size={12} className="mt-0.5 shrink-0" />
                          {w.message}
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="mt-4 flex justify-end">
                    <button
                      onClick={executePlan}
                      disabled={isExecuting || !plan.validation.passed}
                      className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[var(--btn-primary)] text-white text-sm font-medium hover:bg-[var(--btn-primary-hover)] disabled:opacity-50 cursor-pointer disabled:cursor-not-allowed transition"
                    >
                      {isExecuting ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />}
                      Execute Plan (Safe Mode)
                    </button>
                  </div>
                </div>

                {/* Timeline */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <Clock size={14} className="text-[var(--primary-purple)]" /> Execution Timeline
                  </h3>
                  <TimelineView timeline={plan.timeline} totalSeconds={plan.estimated_total_seconds} />
                </div>

                {/* Task cards */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <ListChecks size={14} className="text-[var(--primary-purple)]" /> Task Plan
                  </h3>
                  <div className="space-y-2">
                    {plan.tasks.map((task, i) => (
                      <div
                        key={task.task_id}
                        className="p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] transition"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex items-start gap-3 min-w-0">
                            <span className="text-xs text-[var(--text-muted)] font-mono mt-0.5 shrink-0">
                              {String(i + 1).padStart(2, '0')}
                            </span>
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-[var(--text-primary)]">{task.title}</p>
                              <p className="text-xs text-[var(--text-secondary)] mt-0.5">{task.description}</p>
                              {task.condition && (
                                <p className="text-xs text-[var(--state-warning)] mt-1">Condition: {task.condition}</p>
                              )}
                            </div>
                          </div>
                          <div className="flex flex-col items-end gap-1.5 shrink-0">
                            <ModeBadge mode={task.execution_mode} />
                            <span className="text-xs text-[var(--text-muted)]">{fmtDuration(task.estimated_duration_seconds)}</span>
                          </div>
                        </div>
                        <div className="mt-2.5 flex flex-wrap items-center gap-2">
                          {task.assigned_agent && (
                            <div className="flex items-center gap-1 text-xs text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] rounded px-2 py-0.5">
                              <Users size={10} /> {task.assigned_agent}
                            </div>
                          )}
                          {task.assigned_tool && (
                            <div className="flex items-center gap-1 text-xs text-[var(--state-success)] bg-[var(--state-success-bg)] rounded px-2 py-0.5">
                              <Wrench size={10} /> {task.assigned_tool}
                            </div>
                          )}
                          {task.dependencies.length > 0 && (
                            <span className="text-xs text-[var(--text-muted)]">↳ {task.dependencies.length} dep(s)</span>
                          )}
                          {task.parallel_group && (
                            <span className="text-xs text-[var(--state-success)]">∥ {task.parallel_group}</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── TASKS TAB ──────────────────────────────────────────────── */}
        {activeTab === 'execution' && (
          <div className="space-y-4">
            {!executionId ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Zap size={40} className="opacity-40" />
                <p>No execution running. Start one from the Execution Plan tab.</p>
              </div>
            ) : (
              <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
                  <h3 className="font-semibold text-[var(--text-primary)] text-sm flex items-center gap-2">
                    <Zap size={14} className="text-[var(--primary-purple)]" />
                    Live Execution Engine
                  </h3>
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-1.5 px-2 py-1 rounded bg-[var(--state-info-bg)] border border-[var(--state-info-border)] text-[var(--state-info)] text-xs font-medium uppercase">
                      <Shield size={12} /> Safe Mode: Read-Only
                    </div>
                    {executionData?.status === 'running' && (
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-[var(--state-success)] animate-pulse" />
                        <span className="text-xs text-[var(--state-success)] font-medium">RUNNING</span>
                      </div>
                    )}
                    {executionData?.status === 'completed' && (
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-[var(--state-success)]" />
                        <span className="text-xs text-[var(--state-success)] font-medium">COMPLETED</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)]">
                   <p className="text-sm text-[var(--text-secondary)]">Execution ID: <span className="text-[var(--text-primary)] font-mono font-medium">{executionId}</span></p>
                   {executionData?.aggregated_results && (
                     <div className="mt-4 space-y-3">
                       <h4 className="text-sm font-medium text-[var(--text-primary)]">Execution Summary</h4>
                       <pre className="p-4 bg-[var(--bg-card)] rounded-lg text-xs text-[var(--text-primary)] font-mono overflow-auto border border-[var(--border-app)]">
                         {JSON.stringify(executionData.aggregated_results, null, 2)}
                       </pre>
                     </div>
                   )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── TASKS TAB ──────────────────────────────────────────────── */}
        {activeTab === 'tasks' && (
          <div>
            {!plan ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <ListChecks size={40} className="opacity-40" />
                <p>No tasks in queue. Submit a goal first.</p>
              </div>
            ) : (
              <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs overflow-hidden">
                <div className="p-4 border-b border-[var(--border-app)] bg-[var(--bg-table-header)] flex items-center justify-between">
                  <h3 className="font-semibold text-[var(--text-primary)] text-sm flex items-center gap-2">
                    <ListChecks size={14} className="text-[var(--primary-purple)]" />
                    Task Queue — {plan.total_tasks} tasks
                  </h3>
                  <Badge label="No Execution" color="#6b7280" />
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b border-[var(--border-app)] bg-[var(--bg-table-header)]">
                        {['#', 'Title', 'Mode', 'Priority', 'Agent', 'Tool', 'Duration', 'Status'].map(h => (
                          <th key={h} className="px-4 py-3 text-left text-[var(--text-secondary)] font-semibold uppercase tracking-wider">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {plan.tasks.map((task, i) => (
                        <tr key={task.task_id} className="border-b border-[var(--border-subtle)] hover:bg-[var(--bg-table-row-hover)] transition">
                          <td className="px-4 py-3 text-[var(--text-muted)] font-mono">{String(i + 1).padStart(2, '0')}</td>
                          <td className="px-4 py-3">
                            <p className="text-[var(--text-primary)] font-medium">{task.title}</p>
                            {task.condition && <p className="text-[var(--state-warning)] mt-0.5">If: {task.condition}</p>}
                          </td>
                          <td className="px-4 py-3"><ModeBadge mode={task.execution_mode} /></td>
                          <td className="px-4 py-3">
                            <Badge label={task.priority} color={PRIORITY_COLORS[task.priority]} />
                          </td>
                          <td className="px-4 py-3 text-[var(--primary-purple)] font-medium">{task.assigned_agent || '—'}</td>
                          <td className="px-4 py-3 text-[var(--state-success)] font-medium">{task.assigned_tool || '—'}</td>
                          <td className="px-4 py-3 text-[var(--text-secondary)]">{fmtDuration(task.estimated_duration_seconds)}</td>
                          <td className="px-4 py-3">
                            <Badge label={task.status} color="#6b7280" />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── GRAPH TAB ──────────────────────────────────────────────── */}
        {activeTab === 'graph' && (
          <div className="space-y-4">
            <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
              <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                <GitFork size={14} className="text-[var(--primary-purple)]" /> Task Dependency Graph
              </h3>
              <DependencyGraphView tasks={plan?.tasks || []} graph={plan?.graph} />
            </div>
            {plan?.graph && (
              <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                <h4 className="text-sm font-semibold text-[var(--text-primary)] mb-3">Graph Statistics</h4>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {[
                    { label: 'Nodes', value: plan.graph.nodes?.length || 0 },
                    { label: 'Edges', value: plan.graph.edges?.length || 0 },
                    { label: 'Validation', value: plan.validation.passed ? 'Passed' : 'Issues' },
                    { label: 'Total Tasks', value: plan.total_tasks },
                  ].map(s => (
                    <div key={s.label} className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 border border-[var(--border-app)]">
                      <p className="text-xs text-[var(--text-secondary)]">{s.label}</p>
                      <p className="text-sm font-bold text-[var(--text-primary)] mt-1">{s.value}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── REFLECTION TAB ───────────────────────────────────────────── */}
        {activeTab === 'reflection' && (
          <div className="space-y-4">
            {!executionId ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Shield size={40} className="opacity-40" />
                <p>No execution running. Start one from the Execution Plan tab.</p>
              </div>
            ) : !reflectionData ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-4">
                <Shield size={40} className="opacity-40" />
                <p>No reflection data available.</p>
                <button
                  onClick={triggerReflection}
                  disabled={isReflecting}
                  className="px-4 py-2 rounded-xl bg-[var(--btn-primary)] text-white text-sm hover:bg-[var(--btn-primary-hover)] transition disabled:opacity-50 flex items-center gap-2 cursor-pointer"
                >
                  {isReflecting ? <Loader2 size={16} className="animate-spin" /> : <Brain size={16} />}
                  Trigger Reflection Engine
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                {/* Executive Summary */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-6">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h2 className="text-xl font-bold text-[var(--text-primary)] mb-2 flex items-center gap-2">
                        <Shield size={20} className="text-[var(--primary-purple)]" /> Reflection Engine Brief
                      </h2>
                      <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
                        {reflectionData.executive_summary.split('**Reasoning**')[0] || "Review the comprehensive analysis of the execution plan."}
                      </p>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-3xl font-bold text-[var(--state-success)]">{(reflectionData.overall_confidence * 100).toFixed(1)}%</div>
                      <div className="text-xs text-[var(--text-muted)] uppercase font-semibold tracking-wider">Confidence Score</div>
                    </div>
                  </div>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                    <div className="bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)]">
                      <div className="text-xs text-[var(--text-secondary)] mb-1 uppercase tracking-wide">Risk Level</div>
                      <Badge label={reflectionData.overall_risk_level} color={RISK_COLORS[reflectionData.overall_risk_level.toLowerCase()] || '#6366f1'} />
                    </div>
                    <div className="bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)]">
                      <div className="text-xs text-[var(--text-secondary)] mb-1 uppercase tracking-wide">Alternatives</div>
                      <div className="text-lg font-bold text-[var(--text-primary)]">{reflectionData.alternatives?.length || 0} Options</div>
                    </div>
                    <div className="bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)]">
                      <div className="text-xs text-[var(--text-secondary)] mb-1 uppercase tracking-wide">Verifications</div>
                      <div className="text-lg font-bold text-[var(--text-primary)]">{reflectionData.cross_verification?.verifications?.length || 0} Peer Reviews</div>
                    </div>
                    <div className="bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)]">
                      <div className="text-xs text-[var(--text-secondary)] mb-1 uppercase tracking-wide">Final Status</div>
                      <div className="text-lg font-bold text-[var(--state-warning)]">Pending Approval</div>
                    </div>
                  </div>
                </div>

                {/* Validation & Risk Matrix */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Validations */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <CheckCircle size={14} className="text-[var(--state-success)]" /> Pre-Execution Validations
                    </h3>
                    <div className="space-y-3">
                      {reflectionData.validations?.map((v: any, i: number) => (
                        <div key={i} className="flex items-start gap-3 p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                          {v.passed ? (
                            <CheckCircle size={16} className="text-[var(--state-success)] shrink-0 mt-0.5" />
                          ) : (
                            <AlertTriangle size={16} className="text-[var(--state-error)] shrink-0 mt-0.5" />
                          )}
                          <div>
                            <p className="text-sm font-medium text-[var(--text-primary)]">{v.validator}</p>
                            <p className="text-xs text-[var(--text-secondary)] mt-1">{v.details}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Risks */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <AlertTriangle size={14} className="text-[var(--state-warning)]" /> Risk Analysis
                    </h3>
                    <div className="space-y-3 max-h-80 overflow-y-auto pr-2">
                      {reflectionData.risks?.map((r: any, i: number) => (
                        <div key={i} className="p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-medium text-[var(--text-primary)]">{r.category}</span>
                            <Badge label={r.severity} color={RISK_COLORS[r.severity.toLowerCase()] || '#6366f1'} />
                          </div>
                          <p className="text-xs text-[var(--text-secondary)] mb-2">{r.description}</p>
                          <div className="text-xs px-2 py-1.5 rounded bg-[var(--bg-card)] border border-[var(--border-app)] text-[var(--text-secondary)]">
                            <span className="text-[var(--primary-purple)] font-medium">Mitigation:</span> {r.mitigation_strategy}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Alternatives */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <GitFork size={14} className="text-[var(--primary-purple)]" /> Evaluated Alternatives
                  </h3>
                  <div className="space-y-3">
                    {reflectionData.alternatives?.map((alt: any) => (
                      <div key={alt.rank} className={`p-4 rounded-xl border ${alt.rank === 1 ? 'bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]' : 'bg-[var(--bg-surface-elevated)] border-[var(--border-app)]'}`}>
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <h4 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
                              {alt.rank === 1 && <span className="w-1.5 h-1.5 rounded-full bg-[var(--primary-purple)]" />}
                              {alt.title}
                            </h4>
                            <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-2xl">{alt.description}</p>
                          </div>
                          <div className="text-right shrink-0">
                            <div className="text-sm font-bold text-[var(--text-primary)]">${alt.cost.toLocaleString()}</div>
                            <div className="text-xs text-[var(--text-muted)]">Est. Cost</div>
                          </div>
                        </div>
                        <div className="mt-3 flex items-center gap-4 text-xs">
                          <div className="flex items-center gap-1.5">
                            <span className="text-[var(--text-muted)]">Confidence:</span>
                            <span className={alt.confidence > 0.8 ? 'text-[var(--state-success)] font-medium' : 'text-[var(--state-warning)] font-medium'}>
                              {(alt.confidence * 100).toFixed(0)}%
                            </span>
                          </div>
                          <div className="flex items-center gap-1.5">
                            <span className="text-[var(--text-muted)]">Risk:</span>
                            <span style={{ color: RISK_COLORS[alt.risk.toLowerCase()] || '#9ca3af' }}>{alt.risk}</span>
                          </div>
                          <div className="flex items-center gap-1.5 hidden md:flex">
                            <span className="text-[var(--text-muted)]">Benefit:</span>
                            <span className="text-[var(--text-primary)]">{alt.expected_benefit}</span>
                          </div>
                        </div>
                        {alt.rank === 1 && (
                          <div className="mt-4 pt-4 border-t border-[var(--border-app)] flex justify-end">
                            <button className="px-5 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white text-sm font-medium rounded-lg transition cursor-pointer">
                              Approve & Execute (Production)
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

              </div>
            )}
          </div>
        )}

        {/* ── LEARNING ENGINE TAB ───────────────────────────────────────────── */}
        {activeTab === 'learning' && (
          <div className="space-y-4">
            {!executionId ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Brain size={40} className="opacity-40" />
                <p>No execution running. Learning relies on completed executions.</p>
              </div>
            ) : !learningData?.experiences?.length ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-4">
                <Brain size={40} className="opacity-40" />
                <p>No learning data available for this execution cycle.</p>
                <button
                  onClick={triggerLearning}
                  disabled={isLearning}
                  className="px-4 py-2 rounded-xl bg-[var(--btn-primary)] text-white text-sm hover:bg-[var(--btn-primary-hover)] transition disabled:opacity-50 flex items-center gap-2 cursor-pointer"
                >
                  {isLearning ? <Loader2 size={16} className="animate-spin" /> : <Activity size={16} />}
                  Trigger Learning Pipeline
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                
                {/* 1. Top Metrics */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="bg-[var(--bg-card)] p-4 rounded-xl border border-[var(--border-app)] shadow-xs">
                    <div className="text-xs text-[var(--primary-purple)] mb-1 uppercase tracking-wide font-semibold">Experiences Stored</div>
                    <div className="text-2xl font-bold text-[var(--text-primary)]">{learningData.experiences.length}</div>
                  </div>
                  <div className="bg-[var(--bg-card)] p-4 rounded-xl border border-[var(--border-app)] shadow-xs">
                    <div className="text-xs text-[var(--primary-purple)] mb-1 uppercase tracking-wide font-semibold">Active Policies</div>
                    <div className="text-2xl font-bold text-[var(--text-primary)]">{learningData.policies.length}</div>
                  </div>
                  <div className="bg-[var(--bg-card)] p-4 rounded-xl border border-[var(--border-app)] shadow-xs">
                    <div className="text-xs text-[var(--primary-purple)] mb-1 uppercase tracking-wide font-semibold">Agent Profiles</div>
                    <div className="text-2xl font-bold text-[var(--text-primary)]">{learningData.performance?.agents?.length || 0}</div>
                  </div>
                  <div className="bg-[var(--bg-card)] p-4 rounded-xl border border-[var(--border-app)] shadow-xs">
                    <div className="text-xs text-[var(--primary-purple)] mb-1 uppercase tracking-wide font-semibold">Graph Updates</div>
                    <div className="text-2xl font-bold text-[var(--text-primary)]">{learningData.knowledge?.length || 0}</div>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* 2. Learned Policies */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Shield size={14} className="text-[var(--state-success)]" /> Discovered Policies
                    </h3>
                    <div className="space-y-3 max-h-80 overflow-y-auto pr-2">
                      {learningData.policies.map((p: any, i: number) => (
                        <div key={i} className="p-4 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-xs font-semibold text-[var(--state-success)] uppercase tracking-wider">{p.category}</span>
                            <span className="text-xs text-[var(--text-muted)]">{p.success_rate * 100}% Success</span>
                          </div>
                          <p className="text-sm text-[var(--text-primary)]">{p.description}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* 3. Performance Rankings */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <TrendingUp size={14} className="text-[var(--primary-purple)]" /> Agent Performance Rankings
                    </h3>
                    <div className="space-y-3">
                      {learningData.performance?.agents?.map((agent: any, i: number) => (
                        <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                          <div className="flex items-center gap-3">
                            <div className="w-6 h-6 rounded-full bg-[var(--primary-purple-subtle)] flex items-center justify-center text-xs font-bold text-[var(--primary-purple)]">
                              {i + 1}
                            </div>
                            <div>
                              <p className="text-sm font-medium text-[var(--text-primary)]">{agent.agent_name.replace(/_/g, ' ')}</p>
                              <p className="text-xs text-[var(--text-secondary)]">Avg {agent.average_duration_seconds.toFixed(1)}s</p>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-sm font-bold text-[var(--state-success)]">{(agent.success_rate * 100).toFixed(0)}%</div>
                            <div className="text-xs text-[var(--text-muted)]">Success</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* 4. Experience Repository Timeline */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <Clock size={14} className="text-[var(--state-warning)]" /> Recent Experiences
                  </h3>
                  <div className="space-y-3">
                    {learningData.experiences.slice(0, 5).map((exp: any, i: number) => (
                      <div key={i} className="flex items-start gap-4 p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)]">
                        <div className="mt-1">
                          {exp.success ? (
                            <CheckCircle size={18} className="text-[var(--state-success)]" />
                          ) : (
                            <AlertTriangle size={18} className="text-[var(--state-error)]" />
                          )}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center justify-between mb-1">
                            <h4 className="text-sm font-medium text-[var(--text-primary)] truncate max-w-[200px] md:max-w-md">Goal ID: {exp.goal_id.split('-')[0]}</h4>
                            <span className="text-xs text-[var(--text-muted)]">{new Date(exp.created_at).toLocaleString()}</span>
                          </div>
                          <div className="flex items-center gap-4 text-xs mt-2">
                            <span className="text-[var(--text-secondary)]">Conf: <span className="text-[var(--text-primary)] font-medium">{(exp.confidence_score * 100).toFixed(1)}%</span></span>
                            <span className="text-[var(--text-secondary)]">Risk: <span className="text-[var(--text-primary)] font-medium">{exp.risk_level}</span></span>
                            <span className="text-[var(--text-secondary)]">Memory: <span className="text-[var(--primary-purple)] font-mono text-[10px]">{exp.experience_id.split('-')[0]}</span></span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

              </div>
            )}
          </div>
        )}

        {/* ── COLLABORATION TAB ────────────────────────────────────────── */}
        {activeTab === 'collaboration' && (
          <div className="space-y-5 h-full overflow-y-auto pr-2 pb-10">
            {!collaborationData ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Loader2 className="animate-spin text-[var(--primary-purple)]" size={32} />
                <p>Loading collaboration network data...</p>
              </div>
            ) : (
              <div className="flex flex-col gap-5">
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                  {/* 1. Network Trust Scores */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5 col-span-1">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Shield size={14} className="text-[var(--primary-purple)]" /> Live Trust Scores
                    </h3>
                    <div className="space-y-3">
                      {collaborationData.trust.map((t: any, i: number) => (
                        <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-full bg-[var(--primary-purple-subtle)] flex items-center justify-center">
                              <Users size={14} className="text-[var(--primary-purple)]" />
                            </div>
                            <span className="text-sm font-medium text-[var(--text-primary)]">{t.agent_name}</span>
                          </div>
                          <span className={`text-sm font-bold ${t.score >= 0.8 ? 'text-[var(--state-success)]' : 'text-[var(--state-warning)]'}`}>
                            {(t.score * 100).toFixed(0)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* 2. Collaboration Timeline */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5 col-span-2">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Activity size={14} className="text-[var(--primary-purple)]" /> Collaboration Timeline
                    </h3>
                    <div className="space-y-4 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-[var(--border-app)] before:to-transparent">
                      {collaborationData.history.length === 0 ? (
                        <p className="text-[var(--text-muted)] text-sm text-center">No recent collaborations.</p>
                      ) : (
                        collaborationData.history.map((h: any, i: number) => (
                          <div key={i} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
                            <div className="flex items-center justify-center w-10 h-10 rounded-full border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--primary-purple)] shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow-xs">
                              <Users size={16} />
                            </div>
                            <div className="w-[calc(100%-4rem)] md:w-[calc(50%-2.5rem)] p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] transition">
                              <div className="flex items-center justify-between mb-1">
                                <span className="font-bold text-[var(--text-primary)] text-sm">Collaboration {h.history_id.slice(0, 6)}</span>
                                <span className="text-xs text-[var(--text-muted)]">{new Date(h.created_at).toLocaleTimeString()}</span>
                              </div>
                              <p className="text-xs text-[var(--text-secondary)] mt-2">{h.summary || "Delegation and voting sequence complete."}</p>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                {/* 3. Live Delegations & Negotiations */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <GitBranch size={14} className="text-[var(--primary-purple)]" /> Active Delegations
                    </h3>
                    <div className="flex flex-col items-center justify-center h-32 text-[var(--text-muted)] gap-2 border border-dashed border-[var(--border-app)] rounded-xl">
                      <Users size={24} className="opacity-50" />
                      <p className="text-sm">No active delegations</p>
                    </div>
                  </div>
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Zap size={14} className="text-[var(--primary-purple)]" /> Negotiation & Voting
                    </h3>
                    <div className="flex flex-col items-center justify-center h-32 text-[var(--text-muted)] gap-2 border border-dashed border-[var(--border-app)] rounded-xl">
                      <Target size={24} className="opacity-50" />
                      <p className="text-sm">No active votes or negotiations</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── GOVERNANCE TAB ────────────────────────────────────────────── */}
        {activeTab === 'governance' && (
          <div className="space-y-5 h-full overflow-y-auto pr-2 pb-10">
            {!governanceData ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Loader2 className="animate-spin text-[var(--primary-purple)]" size={32} />
                <p>Loading enterprise governance data...</p>
              </div>
            ) : (
              <div className="flex flex-col gap-5">
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {/* Pending Approvals */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Lock size={14} className="text-[var(--primary-purple)]" /> Pending Approvals
                    </h3>
                    <div className="space-y-3">
                      {governanceData.approvals.length === 0 ? (
                        <p className="text-[var(--text-muted)] text-sm text-center">No pending approvals.</p>
                      ) : (
                        governanceData.approvals.map((app: any, i: number) => (
                          <div key={i} className="flex flex-col gap-2 p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-[var(--text-primary)] text-sm">{app.title}</span>
                              <span className={`text-xs px-2 py-1 rounded-md font-bold ${app.risk_level === 'CRITICAL' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)]' : app.risk_level === 'HIGH' ? 'bg-[var(--state-warning-bg)] text-[var(--state-warning)]' : 'bg-[var(--state-info-bg)] text-[var(--state-info)]'}`}>
                                {app.risk_level} RISK
                              </span>
                            </div>
                            <div className="flex items-center justify-between mt-2">
                              <span className="text-xs text-[var(--text-muted)]">Goal: {app.goal_id.slice(0, 8)}...</span>
                              <div className="flex gap-2">
                                <button className="px-3 py-1 bg-[var(--state-success-bg)] text-[var(--state-success)] text-xs font-semibold rounded hover:opacity-80 transition cursor-pointer">Approve</button>
                                <button className="px-3 py-1 bg-[var(--state-error-bg)] text-[var(--state-error)] text-xs font-semibold rounded hover:opacity-80 transition cursor-pointer">Reject</button>
                              </div>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  {/* Active Policies */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Shield size={14} className="text-[var(--primary-purple)]" /> Active Policies
                    </h3>
                    <div className="space-y-3">
                      {governanceData.policies.length === 0 ? (
                        <p className="text-[var(--text-muted)] text-sm text-center">No active policies configured.</p>
                      ) : (
                        governanceData.policies.map((pol: any, i: number) => (
                          <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                            <div>
                              <span className="font-bold text-[var(--text-primary)] text-sm block">{pol.name}</span>
                              <span className="text-xs text-[var(--text-secondary)]">{pol.category}</span>
                            </div>
                            <span className="text-xs text-[var(--state-success)] bg-[var(--state-success-bg)] px-2 py-1 rounded font-semibold">Active</span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                {/* Audit Logs */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <ListChecks size={14} className="text-[var(--primary-purple)]" /> Enterprise Audit Logs (Immutable)
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="text-[var(--text-secondary)] border-b border-[var(--border-app)]">
                          <th className="pb-2 font-medium">Timestamp</th>
                          <th className="pb-2 font-medium">Event</th>
                          <th className="pb-2 font-medium">Actor</th>
                          <th className="pb-2 font-medium text-right">Cryptographic Hash</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border-subtle)]">
                        {governanceData.audit.length === 0 ? (
                          <tr>
                            <td colSpan={4} className="py-4 text-center text-[var(--text-muted)]">No audit logs available.</td>
                          </tr>
                        ) : (
                          governanceData.audit.map((log: any, i: number) => (
                            <tr key={i} className="text-[var(--text-primary)] hover:bg-[var(--bg-table-row-hover)]">
                              <td className="py-2 text-xs text-[var(--text-secondary)]">{new Date(log.timestamp).toLocaleTimeString()}</td>
                              <td className="py-2 font-medium">{log.event_type}</td>
                              <td className="py-2 text-[var(--text-secondary)]">{log.actor}</td>
                              <td className="py-2 text-xs text-right font-mono text-[var(--text-muted)] truncate max-w-[150px]">{log.hash}</td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── AUTONOMOUS TAB ────────────────────────────────────────────── */}
        {activeTab === 'autonomous' && (
          <div className="space-y-5 h-full overflow-y-auto pr-2 pb-10">
            {!autonomousData ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Loader2 className="animate-spin text-[var(--primary-purple)]" size={32} />
                <p>Loading enterprise autonomous data...</p>
              </div>
            ) : (
              <div className="flex flex-col gap-5">
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {/* Feature Flags */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Lock size={14} className="text-[var(--primary-purple)]" /> Executive Feature Flags
                    </h3>
                    <div className="space-y-3">
                      {Object.keys(autonomousData.flags).length === 0 ? (
                        <p className="text-[var(--text-muted)] text-sm text-center">No feature flags configured.</p>
                      ) : (
                        Object.entries(autonomousData.flags).map(([key, enabled]: any, i: number) => (
                          <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                            <span className="font-bold text-[var(--text-primary)] text-sm block">{key}</span>
                            <button
                              className={`px-3 py-1 text-xs font-bold rounded transition ${enabled ? 'bg-[var(--state-success-bg)] text-[var(--state-success)]' : 'bg-[var(--bg-hover)] text-[var(--text-muted)]'}`}
                            >
                              {enabled ? 'ENABLED' : 'DISABLED'}
                            </button>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  {/* Active Operations */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                      <Play size={14} className="text-[var(--primary-purple)]" /> Live Executions
                    </h3>
                    <div className="space-y-3">
                      {autonomousData.active.length === 0 ? (
                        <p className="text-[var(--text-muted)] text-sm text-center">No active autonomous operations.</p>
                      ) : (
                        autonomousData.active.map((op: any, i: number) => (
                          <div key={i} className="flex items-center justify-between p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)]">
                            <div>
                              <span className="font-bold text-[var(--text-primary)] text-sm block">{op.workflow_type}</span>
                              <span className="text-xs text-[var(--text-secondary)]">ID: {op.execution_id.slice(0,8)}</span>
                            </div>
                            <span className="text-xs text-[var(--state-info)] bg-[var(--state-info-bg)] px-2 py-1 rounded flex items-center gap-2">
                              <Loader2 size={10} className="animate-spin" /> {op.status}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                {/* Execution History */}
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <h3 className="font-semibold text-[var(--text-primary)] mb-4 flex items-center gap-2 text-sm">
                    <ListChecks size={14} className="text-[var(--primary-purple)]" /> Execution & Rollback History
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="text-[var(--text-secondary)] border-b border-[var(--border-app)]">
                          <th className="pb-2 font-medium">Started At</th>
                          <th className="pb-2 font-medium">Workflow Type</th>
                          <th className="pb-2 font-medium">Status</th>
                          <th className="pb-2 font-medium text-right">Execution ID</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border-subtle)]">
                        {autonomousData.history.length === 0 ? (
                          <tr>
                            <td colSpan={4} className="py-4 text-center text-[var(--text-muted)]">No execution history available.</td>
                          </tr>
                        ) : (
                          autonomousData.history.map((op: any, i: number) => (
                            <tr key={i} className="text-[var(--text-primary)] hover:bg-[var(--bg-table-row-hover)]">
                              <td className="py-2 text-xs text-[var(--text-secondary)]">{new Date(op.started_at).toLocaleTimeString()}</td>
                              <td className="py-2 font-medium">{op.workflow_type}</td>
                              <td className="py-2">
                                <span className={`text-xs px-2 py-1 rounded font-bold ${op.status === 'COMPLETED' ? 'text-[var(--state-success)] bg-[var(--state-success-bg)]' : op.status === 'ROLLED_BACK' ? 'text-[var(--state-warning)] bg-[var(--state-warning-bg)]' : 'text-[var(--state-error)] bg-[var(--state-error-bg)]'}`}>
                                  {op.status}
                                </span>
                              </td>
                              <td className="py-2 text-xs text-right font-mono text-[var(--text-muted)] truncate max-w-[150px]">{op.execution_id}</td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── CERTIFICATION TAB ─────────────────────────────────────────── */}
        {activeTab === 'certification' && (
          <div className="space-y-5 h-full overflow-y-auto pr-2 pb-10">
            {!certificationData ? (
              <div className="flex flex-col items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Loader2 className="animate-spin text-[var(--primary-purple)]" size={32} />
                <p>Loading certification metrics...</p>
              </div>
            ) : (
              <div className="flex flex-col gap-6">
                {/* Header Verdict */}
                <div className="flex flex-wrap items-center gap-6 p-6 rounded-2xl bg-[var(--state-success-bg)] border border-[var(--state-success-border)] relative overflow-hidden">
                  <div className="absolute -right-10 -top-10 opacity-10 pointer-events-none text-[var(--state-success)]">
                    <Shield size={200} />
                  </div>
                  <div className="p-4 bg-[var(--bg-card)] rounded-2xl border border-[var(--state-success-border)] shadow-xs">
                    <Shield size={48} className="text-[var(--state-success)]" />
                  </div>
                  <div className="z-10">
                    <h2 className="text-2xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-3 flex-wrap">
                      {certificationData.status === 'CERTIFIED' ? 'EXECUTIVE BRAIN CERTIFIED' : 'CERTIFICATION PENDING'}
                      <span className="text-xs px-2 py-1 bg-[var(--bg-card)] text-[var(--state-success)] rounded-md border border-[var(--state-success-border)]">
                        V{certificationData.version}
                      </span>
                    </h2>
                    <p className="text-[var(--text-secondary)] mt-1">{certificationData.approval_message}</p>
                  </div>
                  <div className="ml-auto text-right z-10">
                    <p className="text-sm text-[var(--state-success)] uppercase font-bold tracking-wider mb-1">Final Score</p>
                    <p className="text-5xl font-black text-[var(--text-primary)]">{certificationData.overall_score}<span className="text-2xl text-[var(--state-success)]">%</span></p>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Module Health Scores */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-5 flex items-center gap-2 text-sm">
                      <Layers size={14} className="text-[var(--primary-purple)]" /> Module Certification Health
                    </h3>
                    <div className="grid grid-cols-2 gap-3">
                      {Object.entries(certificationData.modules).map(([mod, data]: any) => (
                        <div key={mod} className="p-3 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] flex flex-col justify-between">
                          <span className="text-xs text-[var(--text-secondary)] uppercase font-bold tracking-wider mb-2">{mod}</span>
                          <div className="flex items-end justify-between">
                            <span className="text-lg font-bold text-[var(--text-primary)]">{data.score}%</span>
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--state-success-bg)] text-[var(--state-success)] border border-[var(--state-success-border)] font-semibold">{data.status}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Performance Benchmarks */}
                  <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                    <h3 className="font-semibold text-[var(--text-primary)] mb-5 flex items-center gap-2 text-sm">
                      <Cpu size={14} className="text-[var(--primary-purple)]" /> Performance Benchmarks (P99)
                    </h3>
                    <div className="space-y-4">
                      {Object.entries(certificationData.benchmarks).map(([key, val]: any) => (
                        <div key={key} className="flex flex-col gap-1">
                          <div className="flex justify-between items-center text-sm">
                            <span className="text-[var(--text-secondary)] font-medium capitalize">{key.replace(/_/g, ' ')}</span>
                            <span className="text-[var(--text-primary)] font-bold font-mono">
                              {key.includes('latency') ? `${val}ms` : key.includes('availability') ? `${val}%` : val}
                            </span>
                          </div>
                          <div className="w-full bg-[var(--bg-surface-elevated)] rounded-full h-1.5 overflow-hidden">
                            <div 
                              className={`h-full rounded-full ${key.includes('latency') ? 'bg-[var(--state-info)]' : 'bg-[var(--state-success)]'}`} 
                              style={{ width: key.includes('latency') ? `${Math.min(100, (val / 200) * 100)}%` : '100%' }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── STATUS TAB ─────────────────────────────────────────────── */}
        {activeTab === 'status' && (
          <div className="space-y-4">
            {plannerStatus ? (
              <>
                <div className="rounded-2xl border border-[var(--border-app)] bg-[var(--bg-card)] shadow-xs p-5">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-[var(--text-primary)] text-sm flex items-center gap-2">
                      <Activity size={14} className="text-[var(--primary-purple)]" />
                      Planner Status
                    </h3>
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 rounded-full bg-[var(--state-success)] animate-pulse" />
                      <span className="text-xs text-[var(--state-success)] font-medium">
                        {plannerStatus.status}
                      </span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                    {[
                      { label: 'Version', value: plannerStatus.version },
                      { label: 'Plans Generated', value: plannerStatus.plans_in_memory },
                      { label: 'Goals Processed', value: plannerStatus.goals_processed },
                      { label: 'Subsystems', value: Object.keys(plannerStatus.subsystems).length },
                    ].map(m => (
                      <div key={m.label} className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 border border-[var(--border-app)]">
                        <p className="text-xs text-[var(--text-secondary)]">{m.label}</p>
                        <p className="text-sm font-bold text-[var(--text-primary)] mt-1">{m.value}</p>
                      </div>
                    ))}
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {Object.entries(plannerStatus.subsystems).map(([key, sub]: [string, any]) => (
                      <div key={key} className="p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)]">
                        <div className="flex items-center justify-between mb-2">
                          <h4 className="text-sm font-medium text-[var(--text-primary)] capitalize">
                            {key.replace(/_/g, ' ')}
                          </h4>
                          <div className="flex items-center gap-1.5">
                            <div className="w-1.5 h-1.5 rounded-full bg-[var(--state-success)]" />
                            <span className="text-xs text-[var(--state-success)]">{sub.status || 'operational'}</span>
                          </div>
                        </div>
                        <div className="space-y-1">
                          {Object.entries(sub)
                            .filter(([k]) => k !== 'status')
                            .slice(0, 4)
                            .map(([k, v]: [string, any]) => (
                              <div key={k} className="flex justify-between text-xs">
                                <span className="text-[var(--text-secondary)] capitalize">{k.replace(/_/g, ' ')}</span>
                                <span className="text-[var(--text-primary)] font-medium">
                                  {Array.isArray(v) ? v.join(', ') : String(v)}
                                </span>
                              </div>
                            ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="flex items-center justify-center h-64 text-[var(--text-muted)] gap-3">
                <Loader2 size={20} className="animate-spin" />
                <p>Loading planner status…</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
