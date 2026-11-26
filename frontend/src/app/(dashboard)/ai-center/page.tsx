'use client';

import { useState, useEffect, useCallback } from 'react';
import { useToast } from '../../../components/ui/toast';
import { api } from '../../../lib/api';
import { 
  Bot, 
  Play, 
  Shield, 
  TrendingUp, 
  AlertTriangle, 
  Scale, 
  DollarSign, 
  Cpu, 
  Network,
  Terminal,
  CheckCircle,
  Clock,
  XCircle,
  Zap,
  ArrowRight,
  RefreshCw,
  BarChart3,
  Loader2,
  ShoppingCart
} from 'lucide-react';

export default function AICenterPage() {
  const { success, error: showError, info } = useToast();
  const [agentStatuses, setAgentStatuses] = useState<any[]>([]);
  const [collaborationLogs, setCollaborationLogs] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [riskMatrix, setRiskMatrix] = useState<any[]>([]);
  const [isRunningAll, setIsRunningAll] = useState(false);
  const [runningAgent, setRunningAgent] = useState<string | null>(null);
  const [orchestratorResult, setOrchestratorResult] = useState<any>(null);
  const [liveLogs, setLiveLogs] = useState<string[]>([
    'System Node: Multi-Agent AI Orchestrator Online.',
    'All agents reporting healthy status.',
  ]);

  const [expiryStats, setExpiryStats] = useState<any>(null);
  const [promotionStats, setPromotionStats] = useState<any>(null);

  const fetchData = useCallback(async () => {
    try {
      const [statuses, collab, recs, matrix, expiry, promo] = await Promise.allSettled([
        api.agents.getStatuses(),
        api.agents.getCollaborationLogs(),
        api.agents.getAllRecommendations(),
        api.agents.risk.matrix(),
        api.agents.expiry.statistics().catch(() => null),
        api.agents.promotion.statistics().catch(() => null)
      ]);
      if (statuses.status === 'fulfilled') setAgentStatuses(statuses.value || []);
      if (collab.status === 'fulfilled') setCollaborationLogs((collab.value || []).slice(0, 50));
      if (recs.status === 'fulfilled') setRecommendations((recs.value || []).slice(0, 30));
      if (matrix.status === 'fulfilled') setRiskMatrix(matrix.value || []);
      if (expiry.status === 'fulfilled' && expiry.value) setExpiryStats(expiry.value);
      if (promo.status === 'fulfilled' && promo.value) setPromotionStats(promo.value);
    } catch (e) {}
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const addLog = (msg: string) => {
    const ts = new Date().toLocaleTimeString();
    setLiveLogs(prev => [`[${ts}] ${msg}`, ...prev.slice(0, 15)]);
  };

  const handleRunAll = async () => {
    setIsRunningAll(true);
    addLog('ORCHESTRATOR: Initiating multi-agent pipeline...');
    addLog('Phase 1: Inventory Optimization Agent starting...');
    info('Running all AI agents...');
    try {
      const result = await api.agents.runAll();
      setOrchestratorResult(result?.summary || null);
      addLog(`ORCHESTRATOR: Pipeline complete. ${result?.summary?.total_products || 0} products analyzed.`);
      addLog(`Inventory: ${result?.summary?.inventory_recommendations || 0} recs | Cost: ${result?.summary?.cost_recommendations || 0} recs`);
      addLog(`Risk: ${result?.summary?.risk_assessments || 0} assessments | Slow Moving: ${result?.summary?.slow_moving_suggestions || 0} suggestions`);
      success('All agents executed successfully!');
      fetchData();
    } catch (e: any) {
      addLog(`ERROR: Pipeline failed - ${e.message}`);
      showError('Agent pipeline failed');
    }
    setIsRunningAll(false);
  };

  const handleRunSingle = async (agentKey: string, agentLabel: string) => {
    setRunningAgent(agentKey);
    addLog(`MANUAL RUN: ${agentLabel} starting...`);
    try {
      switch (agentKey) {
        case 'inventory': await api.agents.inventory.run(); break;
        case 'cost': await api.agents.cost.run(); break;
        case 'risk': await api.agents.risk.run(); break;
        case 'slow_moving': await api.agents.slowMoving.run(); break;
        case 'executive': await api.agents.executive.run(); break;
        case 'procurement': await api.agents.procurement.run(); break;
        case 'expiry': await api.agents.expiry.run(); break;
        case 'promotion': await api.agents.promotion.run(); break;
        default: break;
      }
      addLog(`${agentLabel}: Execution complete.`);
      success(`${agentLabel} executed successfully!`);
      fetchData();
    } catch (e: any) {
      addLog(`ERROR: ${agentLabel} failed - ${e.message}`);
      showError(`${agentLabel} failed`);
    }
    setRunningAgent(null);
  };

  const agents = [
    {
      key: 'demand_agent', runKey: 'demand', label: 'Demand Intelligence',
      desc: 'Forecasts future demand using XGBoost ML models on historical sales patterns.',
      icon: TrendingUp, color: 'violet', month: 'M3', runnable: false
    },
    {
      key: 'inventory_agent', runKey: 'inventory', label: 'Inventory Optimization',
      desc: 'Calculates safety stock, reorder points, and optimal order quantities.',
      icon: Shield, color: 'emerald', month: 'M4', runnable: true
    },
    {
      key: 'cost_agent', runKey: 'cost', label: 'Cost Optimization',
      desc: 'Compares supplier pricing, evaluates procurement budgets, identifies savings.',
      icon: DollarSign, color: 'rose', month: 'M4', runnable: true
    },
    {
      key: 'risk_agent', runKey: 'risk', label: 'Risk Detection',
      desc: 'Assesses stockout, overstock, and supplier delay risks with mitigation plans.',
      icon: AlertTriangle, color: 'amber', month: 'M4', runnable: true
    },
    {
      key: 'slow_moving_agent', runKey: 'slow_moving', label: 'Slow Moving Product',
      desc: 'Identifies dead stock and slow movers, suggests promotions and clearance.',
      icon: Scale, color: 'cyan', month: 'M4', runnable: true
    },
    {
      key: 'executive_agent', runKey: 'executive', label: 'Executive Decision',
      desc: 'Synthesizes all agent outputs and resolves conflicts using strict priority hierarchy.',
      icon: Bot, color: 'purple', month: 'M5', runnable: true
    },
    {
      key: 'procurement_agent', runKey: 'procurement', label: 'Procurement Agent',
      desc: 'Converts approved executive decisions into optimized supplier purchase orders.',
      icon: ShoppingCart, color: 'blue', month: 'M6', runnable: true
    },
    {
      key: 'expiry_agent', runKey: 'expiry', label: 'Expiry Intelligence',
      desc: 'Predicts expiry risks, calculates losses, and generates early business recommendations.',
      icon: AlertTriangle, color: 'rose', month: 'M9', runnable: true
    },
    {
      key: 'promotion_agent', runKey: 'promotion', label: 'Promotion Intelligence',
      desc: 'Generates promotional campaigns to recover revenue from slow moving and expiring products.',
      icon: TrendingUp, color: 'purple', month: 'M10', runnable: true
    },
  ];

  const getAgentStatus = (agentName: string) => {
    const found = agentStatuses.find((s: any) => s.agent_name === agentName);
    return found || { status: 'Idle', last_run: null, execution_time: 0, records_processed: 0 };
  };

  const statusIcon = (status: string) => {
    switch (status) {
      case 'Success': return <CheckCircle size={12} className="text-[var(--state-success)]" />;
      case 'Running': return <Loader2 size={12} className="text-[var(--primary-purple)] animate-spin" />;
      case 'Failed': return <XCircle size={12} className="text-[var(--state-error)]" />;
      default: return <Clock size={12} className="text-[var(--text-muted)]" />;
    }
  };

  const colorMap: Record<string, string> = {
    violet: 'text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25',
    emerald: 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]',
    rose: 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]',
    amber: 'text-[var(--state-warning)] bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]',
    cyan: 'text-[var(--state-info)] bg-[var(--state-info-bg)] border-[var(--state-info-border)]',
    purple: 'text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25',
    blue: 'text-[var(--state-info)] bg-[var(--state-info-bg)] border-[var(--state-info-border)]',
  };

  const priorityColor = (p: string) => {
    switch (p) {
      case 'Critical': return 'bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]';
      case 'High': return 'bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]';
      case 'Medium': return 'bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]';
      default: return 'bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]';
    }
  };

  const agentLabel = (id: string) => {
    const map: Record<string, string> = {
      demand_agent: 'Demand', inventory_agent: 'Inventory',
      cost_agent: 'Cost', risk_agent: 'Risk', slow_moving_agent: 'Slow Moving'
    };
    return map[id] || id;
  };

  return (
    <div className="space-y-8 pb-12">
      
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-2xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20">
              <Cpu size={18} />
            </div>
            <span>AI Agent Command Center</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Multi-Agent Intelligence Layer — Real-time agent orchestration, collaboration tracking, and recommendation management.
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={fetchData} className="px-3.5 py-2 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)] rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer">
            <RefreshCw size={13} /> Refresh
          </button>
          <button 
            onClick={handleRunAll} 
            disabled={isRunningAll}
            className="px-4 py-2 bg-[var(--btn-primary)] hover:opacity-90 text-white rounded-xl text-xs font-bold transition-all shadow-sm flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
          >
            {isRunningAll ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}
            {isRunningAll ? 'Running Pipeline...' : 'Run All Agents'}
          </button>
        </div>
      </div>

      {/* Orchestrator Summary */}
      {orchestratorResult && (
        <div className="glass-card p-5 border border-[var(--primary-purple)]/30 bg-[var(--primary-purple-subtle)]">
          <div className="flex items-center gap-2 mb-3">
            <Zap size={15} className="text-[var(--primary-purple)]" />
            <span className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider">Last Pipeline Run Summary</span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
            {[
              { label: 'Products', value: orchestratorResult.total_products },
              { label: 'Inventory Recs', value: orchestratorResult.inventory_recommendations },
              { label: 'Cost Recs', value: orchestratorResult.cost_recommendations },
              { label: 'Risk Assessments', value: orchestratorResult.risk_assessments },
              { label: 'Slow Moving', value: orchestratorResult.slow_moving_suggestions },
              { label: 'Total Time', value: `${orchestratorResult.total_execution_time}s` },
            ].map(item => (
              <div key={item.label} className="bg-[var(--bg-card)] rounded-xl p-3 text-center border border-[var(--border-app)]">
                <p className="text-lg font-black text-[var(--text-primary)] font-mono">{item.value}</p>
                <p className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider">{item.label}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TOP SECTION: NETWORK MAP & COMMUNICATIONS CONSOLE */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Agent Collaboration Flow Visualization */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-5 flex items-center gap-2">
            <Network size={15} className="text-[var(--primary-purple)]" />
            <span>Agent Collaboration Flow</span>
            <span className="ml-auto text-[11px] font-mono text-[var(--text-muted)]">{collaborationLogs.length} collaboration events</span>
          </h3>
          
          <div className="relative border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] rounded-xl p-4 min-h-[240px]">
            <svg className="absolute inset-0 w-full h-full" style={{ zIndex: 0 }}>
              <line x1="16%" y1="30%" x2="50%" y2="30%" stroke="var(--primary-purple)" strokeOpacity="0.4" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="16%" y1="30%" x2="50%" y2="70%" stroke="var(--primary-purple)" strokeOpacity="0.3" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="50%" y1="30%" x2="84%" y2="30%" stroke="#10b981" strokeOpacity="0.4" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="50%" y1="30%" x2="50%" y2="70%" stroke="#10b981" strokeOpacity="0.3" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="16%" y1="30%" x2="84%" y2="70%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="16%" y1="30%" x2="50%" y2="90%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="50%" y1="30%" x2="50%" y2="90%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="84%" y1="30%" x2="50%" y2="90%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="50%" y1="70%" x2="50%" y2="90%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="84%" y1="70%" x2="50%" y2="90%" stroke="var(--primary-purple)" strokeOpacity="0.2" strokeWidth="1.5" strokeDasharray="4 3" />
              <line x1="50%" y1="90%" x2="84%" y2="90%" stroke="#3b82f6" strokeOpacity="0.4" strokeWidth="1.5" strokeDasharray="4 3" />
            </svg>

            <div className="absolute top-[15%] left-[8%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--primary-purple)]/40 rounded-full shadow-xs">
                <TrendingUp size={15} className="text-[var(--primary-purple)]" />
              </div>
              <span className="text-[9px] text-[var(--primary-purple)] font-bold">DEMAND</span>
            </div>

            <div className="absolute top-[15%] left-[44%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-success-border)] rounded-full shadow-xs">
                <Shield size={15} className="text-[var(--state-success)]" />
              </div>
              <span className="text-[9px] text-[var(--state-success)] font-bold">INVENTORY</span>
            </div>

            <div className="absolute top-[15%] right-[8%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-error-border)] rounded-full shadow-xs">
                <DollarSign size={15} className="text-[var(--state-error)]" />
              </div>
              <span className="text-[9px] text-[var(--state-error)] font-bold">COST</span>
            </div>

            <div className="absolute top-[52%] left-[44%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-warning-border)] rounded-full shadow-xs">
                <AlertTriangle size={15} className="text-[var(--state-warning)]" />
              </div>
              <span className="text-[9px] text-[var(--state-warning)] font-bold">RISK</span>
            </div>

            <div className="absolute top-[52%] right-[8%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-info-border)] rounded-full shadow-xs">
                <Scale size={15} className="text-[var(--state-info)]" />
              </div>
              <span className="text-[9px] text-[var(--state-info)] font-bold">SLOW MOVE</span>
            </div>

            <div className="absolute bottom-[3%] left-[44%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--primary-purple)]/40 rounded-full shadow-xs">
                <Bot size={15} className="text-[var(--primary-purple)]" />
              </div>
              <span className="text-[9px] text-[var(--primary-purple)] font-bold">EXECUTIVE</span>
            </div>

            <div className="absolute bottom-[3%] right-[8%] z-10 flex flex-col items-center gap-1">
              <div className="p-2.5 bg-[var(--bg-card)] border border-[var(--state-info-border)] rounded-full shadow-xs">
                <ShoppingCart size={15} className="text-[var(--state-info)]" />
              </div>
              <span className="text-[9px] text-[var(--state-info)] font-bold">PROCUREMENT</span>
            </div>

            <div className="absolute top-[23%] left-[27%] z-10 text-[9px] text-[var(--text-muted)] font-mono">forecast →</div>
            <div className="absolute top-[23%] right-[22%] z-10 text-[9px] text-[var(--text-muted)] font-mono">order qty →</div>
          </div>
        </div>

        {/* Live Communications Console */}
        <div className="glass-card p-6 flex flex-col">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <Terminal size={15} className="text-[var(--state-success)]" />
            <span>Live Agent Console</span>
          </h3>
          <div className="flex-1 space-y-2 font-mono text-[11px] text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)] p-4 rounded-xl border border-[var(--border-app)] overflow-y-auto max-h-[260px]">
            {liveLogs.map((log, idx) => (
              <div key={idx} className="leading-relaxed border-b border-[var(--border-subtle)] pb-1.5 last:border-0">
                <span className="text-[var(--primary-purple)] font-bold">&gt;&gt;</span> {log}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Agent Cards Grid */}
      <div>
        <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
          <Cpu size={15} className="text-[var(--primary-purple)]" />
          <span>Agent Fleet Status</span>
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {agents.map((agent) => {
            const Icon = agent.icon;
            const status = getAgentStatus(agent.key);
            const isRunning = runningAgent === agent.runKey;
            return (
              <div key={agent.key} className="glass-card p-5 flex flex-col justify-between min-h-[190px]">
                <div>
                  <div className="flex justify-between items-start gap-2">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-xl border ${colorMap[agent.color]}`}>
                        <Icon size={16} />
                      </div>
                      <div>
                        <h3 className="text-xs font-bold text-[var(--text-primary)] tracking-wide">{agent.label}</h3>
                        <span className="text-[10px] text-[var(--text-muted)] uppercase font-bold tracking-wider">{agent.month} Agent</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] px-2 py-0.5 rounded-full">
                      {statusIcon(status.status)}
                      <span className="text-[10px] text-[var(--text-secondary)] font-bold">{status.status}</span>
                    </div>
                  </div>
                  <p className="text-xs text-[var(--text-secondary)] mt-3 leading-relaxed">{agent.desc}</p>
                </div>

                <div className="pt-3 border-t border-[var(--border-subtle)] flex items-center justify-between mt-4">
                  <div className="flex flex-col">
                    {status.last_run && (
                      <span className="text-[10px] text-[var(--text-muted)] font-mono">
                        Last: {new Date(status.last_run).toLocaleDateString()} ({status.execution_time}s)
                      </span>
                    )}
                  </div>
                  {agent.runnable ? (
                    <button
                      onClick={() => handleRunSingle(agent.runKey, agent.label)}
                      disabled={!!runningAgent || isRunningAll}
                      className={`flex items-center gap-1.5 text-[11px] font-bold uppercase transition-all cursor-pointer px-2.5 py-1 rounded-lg bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] hover:border-[var(--primary-purple)] ${
                        isRunning 
                          ? 'text-[var(--primary-purple)] animate-pulse' 
                          : 'text-[var(--text-primary)]'
                      } disabled:opacity-30`}
                    >
                      {isRunning ? <Loader2 size={11} className="animate-spin" /> : <Play size={11} />}
                      <span>{isRunning ? 'Running...' : 'Execute'}</span>
                    </button>
                  ) : (
                    <span className="text-[10px] text-[var(--text-muted)] italic">{agent.month === 'M5' ? 'Runs via Orchestrator' : 'Use Forecasts'}</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Bottom Section: Recommendations & Collaboration History */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <BarChart3 size={15} className="text-[var(--state-success)]" />
            <span>Agent Recommendations</span>
            <span className="ml-auto text-[11px] font-mono text-[var(--text-muted)]">{recommendations.length} active</span>
          </h3>
          <div className="space-y-2.5 max-h-[400px] overflow-y-auto pr-1">
            {recommendations.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] text-center py-8">Run agents to generate recommendations.</p>
            ) : (
              recommendations.map((rec: any) => (
                <div key={rec.id} className="bg-[var(--bg-surface-elevated)] rounded-xl p-3.5 border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 transition-all">
                  <div className="flex justify-between items-start mb-1.5 gap-2">
                    <span className="text-xs font-bold text-[var(--text-primary)] leading-snug flex-1">{rec.title}</span>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold whitespace-nowrap ${priorityColor(rec.priority)}`}>
                      {rec.priority}
                    </span>
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed mb-2">{rec.description?.substring(0, 120)}...</p>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[var(--text-muted)] font-medium">
                      {agentLabel(rec.agent_id)} Agent • {(rec.confidence_score * 100).toFixed(0)}% conf
                    </span>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${
                      rec.action_status === 'approved' ? 'bg-[var(--state-success-bg)] text-[var(--state-success)]' :
                      rec.action_status === 'dismissed' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)]' :
                      'bg-[var(--bg-card)] text-[var(--text-secondary)] border border-[var(--border-app)]'
                    }`}>
                      {rec.action_status}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <Network size={15} className="text-[var(--primary-purple)]" />
            <span>Agent Collaboration History</span>
            <span className="ml-auto text-[11px] font-mono text-[var(--text-muted)]">{collaborationLogs.length} events</span>
          </h3>
          <div className="space-y-2.5 max-h-[400px] overflow-y-auto pr-1">
            {collaborationLogs.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] text-center py-8">Run agents to see collaboration traces.</p>
            ) : (
              collaborationLogs.map((log: any) => (
                <div key={log.id} className="bg-[var(--bg-surface-elevated)] rounded-xl p-3.5 border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 transition-all">
                  <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                    <span className="text-[10px] font-bold text-[var(--primary-purple)] uppercase">{agentLabel(log.source_agent)}</span>
                    <ArrowRight size={11} className="text-[var(--text-muted)]" />
                    <span className="text-[10px] font-bold text-[var(--state-success)] uppercase">{agentLabel(log.target_agent)}</span>
                    {log.product_name && (
                      <span className="text-[10px] bg-[var(--bg-card)] border border-[var(--border-app)] px-2 py-0.5 rounded-lg text-[var(--text-secondary)] ml-auto">{log.product_name}</span>
                    )}
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] leading-relaxed">{log.collaboration_reason}</p>
                  <span className="text-[10px] text-[var(--text-muted)] font-mono mt-1.5 block">
                    {log.timestamp ? new Date(log.timestamp).toLocaleString() : ''}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Risk Matrix */}
      {riskMatrix.length > 0 && (
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <AlertTriangle size={15} className="text-[var(--state-warning)]" />
            <span>Risk Assessment Matrix</span>
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            {riskMatrix.map((item: any, idx: number) => (
              <div key={idx} className={`rounded-xl p-3 text-center border ${
                item.risk_level === 'Critical' ? 'bg-[var(--state-error-bg)] border-[var(--state-error-border)]' :
                item.risk_level === 'High' ? 'bg-[var(--state-warning-bg)] border-[var(--state-warning-border)]' :
                item.risk_level === 'Medium' ? 'bg-[var(--state-info-bg)] border-[var(--state-info-border)]' :
                'bg-[var(--bg-surface-elevated)] border-[var(--border-app)]'
              }`}>
                <p className="text-xl font-black text-[var(--text-primary)] font-mono">{item.count}</p>
                <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold mt-0.5">{item.risk_type?.replace('_', ' ')}</p>
                <p className={`text-[10px] font-bold mt-0.5 ${
                  item.risk_level === 'Critical' ? 'text-[var(--state-error)]' :
                  item.risk_level === 'High' ? 'text-[var(--state-warning)]' :
                  item.risk_level === 'Medium' ? 'text-[var(--state-info)]' : 'text-[var(--text-muted)]'
                }`}>{item.risk_level}</p>
                <p className="text-[9px] text-[var(--text-muted)] mt-0.5 font-mono">Avg Score: {item.avg_score}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Expiry Intelligence Overview */}
      {expiryStats && (
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <AlertTriangle size={15} className="text-[var(--state-error)]" />
            <span>Expiry Intelligence Overview</span>
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--text-primary)] font-mono">{expiryStats.expiring_batches}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Total Risks</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-warning)] font-mono">{expiryStats.critical_batches}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Critical Batches</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-error)] font-mono">{expiryStats.emergency_batches + expiryStats.expired_batches}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Emergencies</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-error)] font-mono">₹{expiryStats.estimated_loss.toFixed(2)}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Est. Loss</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-success)] font-mono">₹{expiryStats.estimated_recovery.toFixed(2)}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Est. Recovery</p>
            </div>
          </div>
        </div>
      )}

      {/* Promotion Intelligence Overview */}
      {promotionStats && (
        <div className="glass-card p-6">
          <h3 className="text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider mb-4 flex items-center gap-2">
            <TrendingUp size={15} className="text-[var(--primary-purple)]" />
            <span>Promotion Intelligence Engine</span>
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--text-primary)] font-mono">{promotionStats.active_campaigns}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Active Campaigns</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-warning)] font-mono">{promotionStats.total_promotions_generated}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Total Generated</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-success)] font-mono">₹{promotionStats.estimated_recovery.toFixed(2)}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Est. Recovery</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-lg font-black text-[var(--state-info)] font-mono">₹{promotionStats.estimated_loss_prevented.toFixed(2)}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Loss Prevented</p>
            </div>
            <div className="bg-[var(--bg-surface-elevated)] rounded-xl p-3 text-center border border-[var(--border-app)]">
              <p className="text-sm font-black text-[var(--primary-purple)] font-mono mt-1">{new Date(promotionStats.date).toLocaleDateString()}</p>
              <p className="text-[10px] text-[var(--text-secondary)] uppercase font-bold">Last Updated</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
