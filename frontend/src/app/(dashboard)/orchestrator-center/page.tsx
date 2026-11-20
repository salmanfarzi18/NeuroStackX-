"use client";

import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../../../lib/api';
import { useAuthStore } from '../../../store/auth';
import { useToast } from '../../../components/ui/toast';
import { 
  Activity, RefreshCw, Play, AlertTriangle, Cpu, Layers, 
  Clock, CheckCircle2, ChevronRight, HelpCircle, Shield,
  Tag, Trash2, Check, X, RefreshCcw, Database, Settings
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

export default function AutonomousOrchestratorCenter() {
  const { user } = useAuthStore();
  const { success: showSuccess, error: showError, info: showInfo } = useToast();

  const [loading, setLoading] = useState(true);
  const [publishing, setPublishing] = useState(false);
  const [respondingId, setRespondingId] = useState<number | null>(null);

  // Orchestrator State Data
  const [analytics, setAnalytics] = useState<any>(null);
  const [agents, setAgents] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [queue, setQueue] = useState<any[]>([]);
  const [approvals, setApprovals] = useState<any[]>([]);

  // Selected details
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string | null>(null);
  const [selectedWorkflowDetails, setSelectedWorkflowDetails] = useState<any>(null);
  
  // Event publisher form
  const [selectedEvent, setSelectedEvent] = useState<string>("HIGH_DEMAND");
  const [eventPayloadStr, setEventPayloadStr] = useState<string>('{\n  "product_id": 1,\n  "quantity": 100\n}');

  const isStaff = user?.role === 'staff';

  const fetchOrchestratorData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      // 1. Get high-level analytics
      const analyticsRes = await api.orchestrator.getDashboardAnalytics();
      setAnalytics(analyticsRes);

      // 2. Get registered agents
      const agentsRes = await api.orchestrator.getAgents();
      setAgents(agentsRes || []);

      // 3. Get workflow history
      const workflowsRes = await api.orchestrator.getWorkflows();
      setWorkflows(workflowsRes || []);

      // 4. Get active task queue
      const queueRes = await api.orchestrator.getQueue();
      setQueue(queueRes || []);

      // 5. Get approvals queue
      const approvalsRes = await api.orchestrator.getApprovals();
      setApprovals(approvalsRes || []);

      // If a workflow was selected, refresh its details too
      if (selectedWorkflowId) {
        const details = await api.orchestrator.getWorkflowDetails(selectedWorkflowId);
        setSelectedWorkflowDetails(details);
      } else if (workflowsRes && workflowsRes.length > 0) {
        // Auto-select latest workflow
        const latestId = workflowsRes[0].id;
        setSelectedWorkflowId(latestId);
        const details = await api.orchestrator.getWorkflowDetails(latestId);
        setSelectedWorkflowDetails(details);
      }
    } catch (err: any) {
      console.warn("Error synchronizing orchestrator nodes:", err);
      showError(err.message || "Failed to sync with central Orchestrator Agent nodes.");
    } finally {
      setLoading(false);
    }
  }, [selectedWorkflowId, showError]);

  useEffect(() => {
    fetchOrchestratorData();
    
    // Setup polling every 8 seconds for live state updates
    const interval = setInterval(() => {
      fetchOrchestratorData(true);
    }, 8000);
    return () => clearInterval(interval);
  }, [fetchOrchestratorData]);

  // Handle workflow selection
  const handleSelectWorkflow = async (wfId: string) => {
    setSelectedWorkflowId(wfId);
    try {
      const details = await api.orchestrator.getWorkflowDetails(wfId);
      setSelectedWorkflowDetails(details);
    } catch (err: any) {
      showError("Failed to fetch workflow execution steps.");
    }
  };

  // Publish a simulated event
  const handlePublishEvent = async () => {
    if (isStaff) {
      showError("Access Denied: Staff accounts cannot trigger manual pipeline workflows.");
      return;
    }
    
    setPublishing(true);
    showInfo(`Publishing event: ${selectedEvent}...`);
    try {
      let parsedPayload = {};
      try {
        if (eventPayloadStr.trim()) {
          parsedPayload = JSON.parse(eventPayloadStr);
        }
      } catch (jsonErr) {
        throw new Error("Invalid Event Payload JSON format.");
      }

      const res = await api.orchestrator.publishEvent(selectedEvent, parsedPayload);
      showSuccess(`Event Published! Triggered Workflow ID: ${res.workflow.workflow_id}`);
      
      // Auto-select and fetch the new workflow
      setSelectedWorkflowId(res.workflow.workflow_id);
      await fetchOrchestratorData(true);
    } catch (err: any) {
      showError(err.message || "Failed to publish event.");
    } finally {
      setPublishing(false);
    }
  };

  // Respond to approval (Approved / Rejected)
  const handleRespondApproval = async (approvalId: number, action: 'APPROVED' | 'REJECTED') => {
    if (isStaff) {
      showError("Access Denied: Staff accounts cannot approve or reject workflow tasks.");
      return;
    }

    setRespondingId(approvalId);
    showInfo(`Submitting decision: ${action}...`);
    try {
      const reason = action === 'REJECTED' ? "Manager Rejected Action" : undefined;
      const res = await api.orchestrator.respondToApproval(approvalId, action, reason);
      showSuccess(res.message || `Approval responded as ${action}.`);
      await fetchOrchestratorData(true);
    } catch (err: any) {
      showError(err.message || "Failed to submit approval response.");
    } finally {
      setRespondingId(null);
    }
  };

  const getStepStatusBadge = (status: string) => {
    const s = status.toLowerCase();
    if (s === 'completed') return <Badge variant="success">Completed</Badge>;
    if (s === 'running') return <Badge variant="info">Running</Badge>;
    if (s === 'paused_approval') return <Badge variant="warning">Awaiting Approval</Badge>;
    if (s === 'failed') return <Badge variant="destructive">Failed</Badge>;
    return <Badge variant="outline">Queued</Badge>;
  };

  const getStepStatusBg = (status: string) => {
    const s = status.toLowerCase();
    if (s === 'completed') return 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]';
    if (s === 'running') return 'border-[var(--state-info-border)] bg-[var(--state-info-bg)] text-[var(--state-info)] animate-pulse';
    if (s === 'paused_approval') return 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]';
    if (s === 'failed') return 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]';
    return 'border-[var(--border-app)] bg-[var(--bg-surface-elevated)] text-[var(--text-muted)]';
  };

  const getWorkflowStatusBadge = (status: string) => {
    const s = status.toUpperCase();
    if (s === 'COMPLETED') return <Badge variant="success">COMPLETED</Badge>;
    if (s === 'RUNNING') return <Badge variant="info">RUNNING</Badge>;
    if (s === 'PAUSED') return <Badge variant="warning">PAUSED</Badge>;
    if (s === 'FAILED') return <Badge variant="destructive">FAILED</Badge>;
    return <Badge variant="outline">PENDING</Badge>;
  };

  const getAgentStatusColor = (status: string) => {
    const s = status.toLowerCase();
    if (s === 'running') return 'text-[var(--state-info)]';
    if (s === 'failed') return 'text-[var(--state-error)]';
    if (s === 'idle') return 'text-[var(--state-success)]';
    return 'text-[var(--text-muted)]';
  };

  if (loading && !analytics) {
    return (
      <div className="flex h-[75vh] items-center justify-center">
        <div className="text-center space-y-4">
          <Activity className="h-10 w-10 text-[var(--primary-purple)] animate-spin mx-auto" />
          <div className="text-xs font-bold uppercase tracking-widest text-[var(--text-muted)] animate-pulse">
            Booting Central Autonomous Orchestrator System...
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-6 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <Cpu size={22} className="text-[var(--primary-purple)]" />
            <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight uppercase">
              Autonomous Orchestrator Center
            </h2>
          </div>
          <div className="text-xs text-[var(--text-secondary)] mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span>Multi-Agent Operational OS & Event-Driven Process Coordination</span>
            <span className="hidden md:inline text-[var(--text-muted)]">|</span>
            <span className="flex items-center gap-1 font-mono text-[var(--state-success)] font-medium">
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-[var(--state-success)] animate-pulse"></span>
              Event Bus active
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <Button
            variant="outline"
            onClick={() => fetchOrchestratorData(true)}
            title="Refresh logs & statistics"
          >
            <RefreshCw size={14} />
          </Button>
          <Button 
            onClick={fetchOrchestratorData} 
          >
            <RefreshCcw size={14} />
            SYNC FLEET
          </Button>
        </div>
      </div>

      {/* KPI Stats Panel */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Active Workflows</span>
            <span className="text-2xl font-mono font-black text-[var(--state-info)]">
              {analytics?.active_workflows ?? 0}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Running state machines</span>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Completed Workflows</span>
            <span className="text-2xl font-mono font-black text-[var(--state-success)]">
              {analytics?.completed_workflows ?? 0}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Finished success loops</span>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Failed Workflows</span>
            <span className="text-2xl font-mono font-black text-[var(--state-error)]">
              {analytics?.failed_workflows ?? 0}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Incident alerts logged</span>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Task Throughput</span>
            <span className="text-2xl font-mono font-black text-[var(--primary-purple)]">
              {analytics?.task_throughput_tpm ?? 0} <span className="text-xs font-normal text-[var(--text-muted)]">TPM</span>
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Completed steps per minute</span>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Total Task Retries</span>
            <span className="text-2xl font-mono font-black text-[var(--state-warning)]">
              {analytics?.total_retries ?? 0}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Auto failure recoveries</span>
        </Card>

        <Card className="p-4 flex flex-col justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider block">Awaiting Approval</span>
            <span className="text-2xl font-mono font-black text-[var(--state-error)]">
              {analytics?.pending_approvals ?? 0}
            </span>
          </div>
          <span className="text-[10px] text-[var(--text-muted)] mt-2 block">Sensitive gateway gates</span>
        </Card>
      </div>

      {/* Main Grid Section */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Column: Live Workflow Visualizer & Status Grid (7 cols) */}
        <div className="lg:col-span-7 space-y-6">
          
          {/* Live Workflow Graph (Visual DAG Tracker) */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>
                <Layers size={14} className="text-[var(--primary-purple)]" />
                Live Workflow Step-by-Step Graph
              </CardTitle>
              {selectedWorkflowDetails && (
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono text-[var(--text-muted)]">{selectedWorkflowDetails.workflow.id}</span>
                  {getWorkflowStatusBadge(selectedWorkflowDetails.workflow.status)}
                </div>
              )}
            </CardHeader>
            <CardContent className="p-6">
              {!selectedWorkflowDetails ? (
                <div className="p-12 text-center text-[var(--text-muted)] text-xs font-mono">
                  No active or historical workflow selected. Use the workflow history table to inspect execution graphs.
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Workflow Metadata bar */}
                  <div className="flex flex-wrap justify-between items-center gap-3 p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-lg text-xs font-mono">
                    <div>
                      <span className="text-[10px] text-[var(--text-muted)] block uppercase">Template</span>
                      <span className="text-[var(--text-primary)] font-bold">{selectedWorkflowDetails.workflow.template_name}</span>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--text-muted)] block uppercase">Triggering Event</span>
                      <Badge variant="outline">{selectedWorkflowDetails.workflow.trigger_event}</Badge>
                    </div>
                    <div>
                      <span className="text-[10px] text-[var(--text-muted)] block uppercase">Started At</span>
                      <span className="text-[var(--text-secondary)]">{new Date(selectedWorkflowDetails.workflow.started_at).toLocaleTimeString()}</span>
                    </div>
                    {selectedWorkflowDetails.workflow.finished_at && (
                      <div>
                        <span className="text-[10px] text-[var(--text-muted)] block uppercase">Finished At</span>
                        <span className="text-[var(--text-secondary)]">{new Date(selectedWorkflowDetails.workflow.finished_at).toLocaleTimeString()}</span>
                      </div>
                    )}
                  </div>

                  {/* Reactive Step Nodes Line */}
                  <div className="flex flex-col space-y-4 relative">
                    
                    {/* Vertical connecting line */}
                    <div className="absolute left-6 top-6 bottom-6 w-0.5 bg-[var(--border-app)] z-0"></div>

                    {selectedWorkflowDetails.tasks.map((task: any, idx: number) => {
                      const statusColor = getStepStatusBg(task.status);
                      return (
                        <div key={task.id} className="flex items-start gap-4 relative z-10">
                          {/* Step Index Circle */}
                          <div className={`w-12 h-12 rounded-full border flex items-center justify-center shrink-0 font-mono font-black text-sm transition-all duration-300 ${statusColor}`}>
                            {idx + 1}
                          </div>
                          
                          {/* Step Card Content */}
                          <div className="flex-1 p-3.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] space-y-1">
                            <div className="flex justify-between items-start">
                              <span className="font-bold text-[var(--text-primary)] text-xs">{task.agent_name}</span>
                              {getStepStatusBadge(task.status)}
                            </div>
                            
                            <div className="text-[10px] text-[var(--text-secondary)] flex flex-wrap gap-x-4 gap-y-1">
                              {task.started_at && (
                                <span>Started: {new Date(task.started_at).toLocaleTimeString()}</span>
                              )}
                              {task.finished_at && (
                                <span>Duration: {((new Date(task.finished_at).getTime() - new Date(task.started_at).getTime()) / 1000).toFixed(1)}s</span>
                              )}
                              {task.retry_count > 0 && (
                                <span className="text-[var(--state-warning)] font-bold">Retries: {task.retry_count}/{task.max_retries}</span>
                              )}
                            </div>

                            {task.error_message && (
                              <div className="mt-2 p-2 bg-[var(--state-error-bg)] border border-[var(--state-error-border)] text-[var(--state-error)] text-[10px] rounded font-mono break-words">
                                <span className="font-bold">Error:</span> {task.error_message}
                              </div>
                            )}

                            {task.status === 'paused_approval' && (
                              <div className="mt-2 p-2 bg-[var(--state-warning-bg)] border border-[var(--state-warning-border)] text-[var(--state-warning)] text-[10px] rounded animate-pulse font-mono flex items-center gap-1.5">
                                <AlertTriangle size={12} />
                                <span>Pausing for Manager Approval. Respond in Approval Queue panel.</span>
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Agent Status Grid (11 Agents) */}
          <Card>
            <CardHeader>
              <CardTitle>
                <Cpu size={14} className="text-[var(--primary-purple)]" />
                Fleet Registered Agents Grid
              </CardTitle>
            </CardHeader>
            <CardContent className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {agents.map((agent) => (
                  <div 
                    key={agent.agent_name} 
                    className="p-3.5 rounded-lg border border-[var(--border-app)] bg-[var(--bg-surface-elevated)] space-y-2.5 hover:border-[var(--primary-purple)]/40 transition-all text-xs"
                  >
                    <div className="flex justify-between items-start">
                      <span className="font-black text-[var(--text-primary)]">{agent.agent_name}</span>
                      <span className={`font-mono font-bold ${getAgentStatusColor(agent.status)}`}>
                        {agent.status}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-2 font-mono text-[10px] text-[var(--text-secondary)]">
                      <div>
                        <span>Health:</span>
                        <span className="text-[var(--text-primary)] block font-bold">{agent.health.toFixed(0)}%</span>
                      </div>
                      <div>
                        <span>Success Rate:</span>
                        <span className="text-[var(--text-primary)] block font-bold">{agent.success_rate.toFixed(0)}%</span>
                      </div>
                      <div>
                        <span>Avg Duration:</span>
                        <span className="text-[var(--text-primary)] block font-bold">{agent.average_execution_time.toFixed(1)}s</span>
                      </div>
                      <div>
                        <span>Queue Size:</span>
                        <span className="text-[var(--text-primary)] block font-bold">{agent.queue_size} tasks</span>
                      </div>
                    </div>

                    {agent.current_task && (
                      <div className="p-1.5 rounded bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] text-[9px] text-[var(--primary-purple)] font-mono truncate">
                        Task: {agent.current_task}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

        </div>

        {/* Right Column: Trigger Center, Approvals Queue, Task History (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          
          {/* Dynamic Event Publisher (Trigger Box) */}
          <Card>
            <CardHeader>
              <CardTitle>
                <Play size={14} className="text-[var(--primary-purple)]" />
                Dynamic Event Bus Sandbox
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-widest block">Select Bus Event</label>
                <select 
                  value={selectedEvent}
                  onChange={(e) => setSelectedEvent(e.target.value)}
                  disabled={publishing || isStaff}
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-lg text-xs p-2 text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)] disabled:opacity-50"
                >
                  <option value="HIGH_DEMAND">HIGH_DEMAND (Low Stock template)</option>
                  <option value="STOCK_OUT">STOCK_OUT (Low Stock template)</option>
                  <option value="STOCK_LOW">STOCK_LOW (Low Stock template)</option>
                  <option value="EXPIRY_ALERT">EXPIRY_ALERT (Expiry template)</option>
                  <option value="PRODUCT_DETECTED">PRODUCT_DETECTED (Vision Detection template)</option>
                  <option value="CAMERA_DETECTED">CAMERA_DETECTED (Vision Detection template)</option>
                  <option value="BARCODE_SCANNED">BARCODE_SCANNED (Vision Detection template)</option>
                  <option value="OCR_COMPLETED">OCR_COMPLETED (Vision Detection template)</option>
                  <option value="NEW_BATCH">NEW_BATCH (New Batch template)</option>
                  <option value="PROMOTION_STARTED">PROMOTION_STARTED (Promo template)</option>
                  <option value="PROMOTION_FINISHED">PROMOTION_FINISHED (Promo analysis)</option>
                  <option value="PURCHASE_COMPLETED">PURCHASE_COMPLETED (Replenishment)</option>
                  <option value="INVENTORY_UPDATED">INVENTORY_UPDATED (Inventory Audit)</option>
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-[10px] font-bold text-[var(--text-secondary)] uppercase tracking-widest block">Event Payload (JSON)</label>
                <textarea 
                  rows={4}
                  value={eventPayloadStr}
                  onChange={(e) => setEventPayloadStr(e.target.value)}
                  disabled={publishing || isStaff}
                  className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-lg text-xs p-2 text-[var(--text-primary)] font-mono focus:outline-none focus:border-[var(--border-focus)] disabled:opacity-50"
                ></textarea>
              </div>

              <Button 
                onClick={handlePublishEvent}
                disabled={publishing || isStaff}
                className="w-full"
                variant="purple"
              >
                <Play size={12} className={publishing ? 'animate-spin' : ''} />
                {publishing ? 'PUBLISHING EVENT...' : 'PUBLISH SIMULATED EVENT'}
              </Button>
            </CardContent>
          </Card>

          {/* Manager Approvals Queue */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>
                <Shield size={14} className="text-[var(--primary-purple)]" />
                Manager Approvals Queue
              </CardTitle>
              <Badge variant="destructive">{approvals.filter(a => a.status === 'Pending').length} PENDING</Badge>
            </CardHeader>
            <CardContent className="p-0">
              {approvals.length === 0 ? (
                <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                  No approval requests currently recorded.
                </div>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] max-h-[300px] overflow-y-auto">
                  {approvals.map((app) => (
                    <div key={app.id} className="p-4 space-y-2.5 text-xs hover:bg-[var(--bg-table-row-hover)]">
                      <div className="flex justify-between items-start">
                        <div className="space-y-0.5">
                          <span className="font-black text-[var(--text-primary)] block">{app.action_type}</span>
                          <span className="text-[10px] text-[var(--text-muted)] font-mono">Workflow: {app.workflow_id}</span>
                        </div>
                        <Badge variant={
                          app.status === 'Pending' ? 'warning' :
                          app.status === 'Approved' || app.status === 'Executed' ? 'success' : 'destructive'
                        }>
                          {app.status}
                        </Badge>
                      </div>

                      <p className="text-[var(--text-secondary)] leading-snug">{app.summary}</p>

                      {app.status === 'Pending' && (
                        <div className="flex gap-2 justify-end pt-1">
                          <Button 
                            variant="outline"
                            onClick={() => handleRespondApproval(app.id, 'REJECTED')}
                            disabled={respondingId !== null || isStaff}
                            className="h-8 text-[11px]"
                          >
                            <X size={12} className="text-[var(--state-error)]" />
                            Reject
                          </Button>
                          <Button 
                            variant="purple"
                            onClick={() => handleRespondApproval(app.id, 'APPROVED')}
                            disabled={respondingId !== null || isStaff}
                            className="h-8 text-[11px]"
                          >
                            <Check size={12} />
                            Approve
                          </Button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Workflow History */}
          <Card>
            <CardHeader>
              <CardTitle>
                <Clock size={14} className="text-[var(--primary-purple)]" />
                Workflow History Log
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              {workflows.length === 0 ? (
                <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                  No workflow history available.
                </div>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] max-h-[300px] overflow-y-auto">
                  {workflows.map((wf) => {
                    const isSelected = selectedWorkflowId === wf.id;
                    return (
                      <button
                        key={wf.id}
                        onClick={() => handleSelectWorkflow(wf.id)}
                        className={`w-full text-left p-3.5 hover:bg-[var(--bg-table-row-hover)] transition-all flex justify-between items-center text-xs cursor-pointer ${
                          isSelected ? 'bg-[var(--primary-purple-subtle)] border-l-2 border-[var(--primary-purple)]' : 'border-l-2 border-transparent'
                        }`}
                      >
                        <div className="space-y-1 max-w-[70%]">
                          <span className="font-bold text-[var(--text-primary)] block truncate">{wf.template_name}</span>
                          <div className="text-[10px] text-[var(--text-muted)] font-mono space-x-2">
                            <span>ID: {wf.id}</span>
                            <span>Trigger: {wf.trigger_event}</span>
                          </div>
                        </div>
                        <div className="flex flex-col items-end gap-1.5">
                          {getWorkflowStatusBadge(wf.status)}
                          <span className="text-[10px] text-[var(--text-muted)] font-mono">
                            {new Date(wf.started_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                          </span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Active Tasks Queue */}
          <Card>
            <CardHeader>
              <CardTitle>
                <Database size={14} className="text-[var(--primary-purple)]" />
                Active Tasks Queue Log
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              {queue.length === 0 ? (
                <div className="p-8 text-center text-[var(--text-muted)] text-xs">
                  Tasks queue is currently empty.
                </div>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] max-h-[250px] overflow-y-auto">
                  {queue.map((task) => (
                    <div key={task.id} className="p-3 hover:bg-[var(--bg-table-row-hover)] flex justify-between items-center text-xs">
                      <div className="space-y-1">
                        <span className="font-bold text-[var(--text-primary)] block">{task.agent_name}</span>
                        <div className="text-[10px] text-[var(--text-muted)] font-mono space-x-2">
                          <span>Task ID: {task.id}</span>
                          <span>Priority: {task.priority}</span>
                        </div>
                      </div>
                      <div className="flex flex-col items-end gap-1">
                        {getStepStatusBadge(task.status)}
                        {task.retry_count > 0 && (
                          <span className="text-[10px] text-[var(--state-warning)] font-bold">Retry: {task.retry_count}</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

        </div>

      </div>

    </div>
  );
}
