import { useAuthStore } from '../store/auth';
import { apiBaseUrl, WORKSPACE_AUTH_TIMEOUT_MS } from './api-origin';

export class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
  }
}

export async function fetchAPI(endpoint: string, options: RequestInit = {}) {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let response;
  try {
    response = await fetch(`${apiBaseUrl()}${endpoint}`, {
      ...options,
      headers,
      credentials: 'same-origin',
      cache: 'no-store',
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw new ApiError('The server took too long to respond. Please try again.', 504);
    }
    console.warn(`[API] Network error on ${endpoint}. Backend may be offline or starting up.`);
    throw new ApiError('The workspace service is unreachable. Try again in a moment.');
  }

  if (response.status === 401) {
    // Session expired
    useAuthStore.getState().setUser(null);
    if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
      window.location.href = '/login';
    }
  }

  if (!response.ok) {
    let errorMsg = response.status >= 500
      ? 'The workspace service is temporarily unavailable. Try again in a moment.'
      : 'The workspace could not complete this request.';
    try {
      const errData = await response.json();
      if (typeof errData.detail === 'string') errorMsg = errData.detail;
    } catch (e) {}
    throw new ApiError(errorMsg, response.status);
  }

  if (response.status === 244 || response.status === 204) {
    return null;
  }

  const json = await response.json();
  
  // Unwrap standard response envelope if present
  if (json && typeof json === 'object' && 'success' in json && 'data' in json) {
    return json.data;
  }
  
  return json;
}

export const api_base = {
  auth: {
    login: async (username: string, password: string) => {
      const user = await fetchAPI('/auth/session', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
        signal: AbortSignal.timeout(WORKSPACE_AUTH_TIMEOUT_MS),
      });
      useAuthStore.getState().setUser(user);
      return user;
    },
    me: async () => {
      return fetchAPI('/auth/me');
    },
    logout: async () => {
      await fetchAPI('/auth/logout', { method: 'POST' });
      useAuthStore.getState().setUser(null);
    },
  },
  
  products: {
    list: () => fetchAPI('/products/'),
    getAll: () => fetchAPI('/products/'), // Alias for backwards compatibility
    get: (id: number) => fetchAPI(`/products/${id}`),
    create: (data: any) => fetchAPI('/products/', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: number, data: any) => fetchAPI(`/products/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id: number) => fetchAPI(`/products/${id}`, { method: 'DELETE' }),
  },

  suppliers: {
    list: () => fetchAPI('/suppliers/'),
    getAll: () => fetchAPI('/suppliers/'), // Alias for backwards compatibility
    create: (data: any) => fetchAPI('/suppliers/', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: number, data: any) => fetchAPI(`/suppliers/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id: number) => fetchAPI(`/suppliers/${id}`, { method: 'DELETE' }),
  },

  inventory: {
    list: () => fetchAPI('/inventory/'),
    listLowStock: () => fetchAPI('/inventory/low-stock'),
    update: (productId: number, data: any) => fetchAPI(`/inventory/${productId}`, { method: 'PUT', body: JSON.stringify(data) }),
    adjust: (productId: number, change: number) => fetchAPI(`/inventory/${productId}/adjust`, { 
      method: 'POST', 
      body: JSON.stringify({ quantity_change: change }) 
    }),
  },

  sales: {
    list: () => fetchAPI('/sales/'),
    create: (data: any) => fetchAPI('/sales/', { method: 'POST', body: JSON.stringify(data) }),
  },

  expenses: {
    list: () => fetchAPI('/expenses/'),
    create: (data: any) => fetchAPI('/expenses/', { method: 'POST', body: JSON.stringify(data) }),
    delete: (id: number) => fetchAPI(`/expenses/${id}`, { method: 'DELETE' }),
  },

  dashboard: {
    getSummary: () => fetchAPI('/dashboard/summary'),
    getWidgets: () => fetchAPI('/dashboard/widgets'),
    getCharts: () => fetchAPI('/dashboard/charts'),
  },

  ai: {
    getForecasts: () => fetchAPI('/dashboard/forecasts'),
    getRecommendations: () => fetchAPI('/dashboard/recommendations'),
    updateRecommendation: (id: number, status: string) => fetchAPI(`/dashboard/recommendations/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ action_status: status })
    }),
    getDecisions: () => fetchAPI('/dashboard/decisions'),
    updateDecision: (id: number, status: string) => fetchAPI(`/dashboard/decisions/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ status })
    }),
  },

  users: {
    list: () => fetchAPI('/users/'),
    create: (data: any) => fetchAPI('/users/', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: number, data: any) => fetchAPI(`/users/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id: number) => fetchAPI(`/users/${id}`, { method: 'DELETE' }),
  },
  
  forecast: {
    list: () => fetchAPI('/forecast/all'),
    get: (id: number) => fetchAPI(`/forecast/product/${id}`),
    topDemand: () => fetchAPI('/forecast/top-demand'),
    stockoutRisk: () => fetchAPI('/forecast/stockout-risk'),
    run: () => fetchAPI('/forecast/run', { method: 'POST' }),
  },

  // ==================== MONTH 4: MULTI-AGENT INTELLIGENCE ====================
  agents: {
    // Orchestrator
    runAll: () => fetchAPI('/agents/orchestrator/run-all', { method: 'POST' }),
    getStatuses: () => fetchAPI('/agents/orchestrator/status'),
    getCollaborationLogs: () => fetchAPI('/agents/orchestrator/collaboration-logs'),
    getAllRecommendations: () => fetchAPI('/agents/orchestrator/recommendations'),
    getRecommendationsByAgent: (agentId: string) => fetchAPI(`/agents/orchestrator/recommendations/by-agent/${agentId}`),
    updateRecommendationStatus: (id: number, status: string) => fetchAPI(`/agents/orchestrator/recommendations/${id}/status?status=${status}`, { method: 'PUT' }),
    
    // Individual agents
    inventory: {
      run: () => fetchAPI('/agents/inventory/run', { method: 'POST' }),
      recommendations: () => fetchAPI('/agents/inventory/recommendations'),
    },
    cost: {
      run: () => fetchAPI('/agents/cost/run', { method: 'POST' }),
      recommendations: () => fetchAPI('/agents/cost/recommendations'),
    },
    risk: {
      run: () => fetchAPI('/agents/risk/run', { method: 'POST' }),
      assessments: () => fetchAPI('/agents/risk/assessments'),
      matrix: () => fetchAPI('/agents/risk/matrix'),
    },
    fastMoving: {
      getAssessments: () => fetchAPI('/agents/fast-moving/assessments'),
      getStatistics: () => fetchAPI('/agents/fast-moving/statistics'),
      getStockoutRisk: () => fetchAPI('/agents/fast-moving/stockout-risk'),
      getHighGrowth: () => fetchAPI('/agents/fast-moving/high-growth'),
      getExplosiveDemand: () => fetchAPI('/agents/fast-moving/explosive-demand'),
      getAssessment: (id: number) => fetchAPI(`/agents/fast-moving/product/${id}`),
      runAnalysis: () => fetchAPI('/agents/fast-moving/run', { method: 'POST' }),
    },
    slowMoving: {
      run: () => fetchAPI('/agents/slow-moving/run', { method: 'POST' }),
      promotions: () => fetchAPI('/agents/slow-moving/promotions'),
    },
    expiry: {
      run: () => fetchAPI('/expiry-agent/run', { method: 'POST' }),
      assessments: () => fetchAPI('/expiry-agent/assessments'),
      statistics: () => fetchAPI('/expiry-agent/statistics'),
    },
    promotion: {
      run: () => fetchAPI('/promotion-agent/run', { method: 'POST' }),
      campaigns: () => fetchAPI('/promotion-agent/campaigns'),
      recommendations: () => fetchAPI('/promotion-agent/recommendations'),
      statistics: () => fetchAPI('/promotion-agent/statistics'),
      highPriority: () => fetchAPI('/promotion-agent/high-priority'),
    },
    
    // Month 5 & 6: Executive Agent & Decision Intelligence
    executive: {
      run: () => fetchAPI('/agents/executive/run', { method: 'POST' }),
      decisions: () => fetchAPI('/agents/executive/decisions'),
      getDecision: (id: number) => fetchAPI(`/agents/executive/decisions/${id}`),
      highPriority: () => fetchAPI('/agents/executive/high-priority'),
      conflicts: () => fetchAPI('/agents/executive/conflicts'),
      simulations: () => fetchAPI('/agents/executive/simulations'),
      knowledgeBase: () => fetchAPI('/agents/executive/knowledge-base'),
      updateStatus: (id: number, status: string) => fetchAPI(`/agents/executive/decisions/${id}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status })
      }),
      approve: (id: number) => fetchAPI(`/agents/executive/decisions/${id}/approve`, { method: 'PUT' }),
      reject: (id: number) => fetchAPI(`/agents/executive/decisions/${id}/reject`, { method: 'PUT' }),
    },
    // Month 6: Procurement Agent
    procurement: {
      run: () => fetchAPI('/agents/procurement/run', { method: 'POST' }),
      plans: () => fetchAPI('/agents/procurement/plans'),
    },
    // Month 6: Generative AI Assistant & Reports
    assistant: {
      chat: (message: string) => fetchAPI('/ai/chat', { method: 'POST', body: JSON.stringify({ message }) }),
      explainDecision: (id: number) => fetchAPI(`/ai/explain-decision/${id}`),
      explainProcurement: (id: number) => fetchAPI(`/ai/explain-procurement/${id}`),
      explainAgent: (agent: string) => fetchAPI(`/ai/explain-agent/${agent}`),
      executiveSummary: () => fetchAPI('/ai/executive-summary'),
      insights: () => fetchAPI('/ai/insights'),
      generateReport: (reportType: string, fileFormat: string) => fetchAPI('/ai/generate-report', {
        method: 'POST',
        body: JSON.stringify({ report_type: reportType, file_format: fileFormat })
      }),
      reports: () => fetchAPI('/ai/reports'),
      settings: () => fetchAPI('/ai/settings'),
      updateSetting: (key: string, value: string) => fetchAPI('/ai/settings', {
        method: 'POST',
        body: JSON.stringify({ setting_key: key, setting_value: value })
      }),
    },
    // Month 6: Vision Intelligence
    vision: {
      getStatus: () => fetchAPI('/vision/status'),
      getStatistics: () => fetchAPI('/vision/statistics'),
      getDetections: () => fetchAPI('/vision/detections'),
      getAudits: () => fetchAPI('/vision/audits'),
      capture: (payload: { image_data: string }) => fetchAPI('/vision/capture', { method: 'POST', body: JSON.stringify(payload) }),
      train: () => fetchAPI('/vision/train', { method: 'POST' }),
    },
  },
  assistant: {
    chat: (
      message: string, history: { role: 'user' | 'assistant'; content: string }[] = [],
      mode: 'warehouse' | 'general' = 'warehouse',
    ) => fetchAPI('/ai/chat', { method: 'POST', body: JSON.stringify({ message, history, mode }) }),
    explainDecision: (id: number) => fetchAPI(`/ai/explain-decision/${id}`),
    explainProcurement: (id: number) => fetchAPI(`/ai/explain-procurement/${id}`),
    explainAgent: (agent: string) => fetchAPI(`/ai/explain-agent/${agent}`),
    executiveSummary: () => fetchAPI('/ai/executive-summary'),
    insights: () => fetchAPI('/ai/insights'),
    generateReport: (reportType: string, fileFormat: string, dates?: { start_date: string; end_date: string }) => fetchAPI('/ai/generate-report', {
      method: 'POST',
      body: JSON.stringify({ report_type: reportType, file_format: fileFormat, ...dates })
    }),
    reports: () => fetchAPI('/ai/reports'),
    settings: () => fetchAPI('/ai/settings'),
    updateSetting: (key: string, value: string) => fetchAPI('/ai/settings', {
      method: 'POST',
      body: JSON.stringify({ setting_key: key, setting_value: value })
    }),
  },
  // ==================== PHASE 8: PRODUCT REGISTRATION ====================
  registration: {
    lookupBarcode: (barcode: string) => fetchAPI('/batch/lookup', { method: 'POST', body: JSON.stringify({ barcode }) }),
    registerBatch: (data: any) => fetchAPI('/batch/register', { method: 'POST', body: JSON.stringify(data) }),
    getAllBatches: () => fetchAPI('/batch/all'),
    getBatchesForProduct: (productId: number) => fetchAPI(`/batch/product/${productId}`),
    getBatch: (batchId: number) => fetchAPI(`/batch/${batchId}`),
    updateBatch: (batchId: number, quantity: number) => fetchAPI(`/batch/${batchId}?quantity=${quantity}`, { method: 'PUT' }),
    deleteBatch: (batchId: number) => fetchAPI(`/batch/${batchId}`, { method: 'DELETE' }),
    getStats: () => fetchAPI('/batch/stats/summary')
  },
  // ==================== PHASE 12: VISION INTELLIGENCE ====================
  vision: {
    train: () => fetchAPI('/vision/train', { method: 'POST' }),
    getTrainingStatus: () => fetchAPI('/vision/train/status'),
    startCamera: () => fetchAPI('/vision/start', { method: 'POST' }),
    stopCamera: () => fetchAPI('/vision/stop', { method: 'POST' }),
    scan: () => fetchAPI('/vision/scan', { method: 'POST' }),
    capture: (data: {image_data: string}) => fetchAPI('/vision/capture', { method: 'POST', body: JSON.stringify(data) }),
    getDetections: () => fetchAPI('/vision/detections'),
    getAudits: () => fetchAPI('/vision/audits'),
    getStatus: () => fetchAPI('/vision/status'),
    getStatistics: () => fetchAPI('/vision/statistics'),
  },
  orchestrator: {
    runOrchestrator: () => fetchAPI('/orchestrator/run', { method: 'POST' }),
    getHealth: () => fetchAPI('/orchestrator/health'),
    getIncidents: () => fetchAPI('/orchestrator/incidents'),
    resolveIncident: (id: number) => fetchAPI(`/orchestrator/incidents/${id}/resolve`, { method: 'PUT' }),
    getDecisions: () => fetchAPI('/orchestrator/decisions'),
    approveDecision: (id: number) => fetchAPI(`/orchestrator/decisions/${id}/approve`, { method: 'PUT' }),
    dismissDecision: (id: number) => fetchAPI(`/orchestrator/decisions/${id}/dismiss`, { method: 'PUT' }),
    getTimeline: () => fetchAPI('/orchestrator/timeline'),
    getAnalytics: () => fetchAPI('/orchestrator/analytics'),
    getRuns: () => fetchAPI('/orchestrator/runs'),
    getAgents: () => fetchAPI('/orchestrator/agents'),
    getWorkflows: () => fetchAPI('/orchestrator/workflows'),
    getWorkflowDetails: (id: string) => fetchAPI(`/orchestrator/workflows/${id}`),
    getQueue: () => fetchAPI('/orchestrator/queue'),
    publishEvent: (eventType: string, payload: any = {}) => fetchAPI('/orchestrator/publish', { method: 'POST', body: JSON.stringify({ event_type: eventType, payload }) }),
    getApprovals: () => fetchAPI('/orchestrator/approvals'),
    respondToApproval: (id: number, action: string, rejectionReason?: string) => fetchAPI(`/orchestrator/approvals/${id}/respond`, { method: 'POST', body: JSON.stringify({ action, rejection_reason: rejectionReason }) }),
    getDashboardAnalytics: () => fetchAPI('/orchestrator/analytics/dashboard'),
  },
  digitalTwin: {
    run: () => fetchAPI('/digital-twin/run', { method: 'POST' }),
    health: () => fetchAPI('/digital-twin/health'),
    racks: () => fetchAPI('/digital-twin/racks'),
    zones: () => fetchAPI('/digital-twin/zones'),
    events: () => fetchAPI('/digital-twin/events'),
    optimization: () => fetchAPI('/digital-twin/optimization'),
    predictive: () => fetchAPI('/digital-twin/predictive'),
    statistics: () => fetchAPI('/digital-twin/statistics'),
    simulate: (scenario: string) => fetchAPI(`/digital-twin/simulate?scenario=${scenario}`, { method: 'POST' }),
    dashboard: () => fetchAPI('/digital-twin/dashboard'),
  },
  iot: {
    listDevices: () => fetchAPI('/iot/devices'),
    getDevice: (id: string) => fetchAPI(`/iot/devices/${id}`),
    registerDevice: (data: any) => fetchAPI('/iot/devices', { method: 'POST', body: JSON.stringify(data) }),
    updateDevice: (id: string, data: any) => fetchAPI(`/iot/devices/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    deleteDevice: (id: string) => fetchAPI(`/iot/devices/${id}`, { method: 'DELETE' }),
    executeDeviceAction: (id: string, actionData: { action_type: string; pin?: number; pin_value?: number; event_type?: string }) => 
      fetchAPI(`/iot/devices/${id}/action`, { method: 'POST', body: JSON.stringify(actionData) }),
    getTelemetry: (limit = 50) => fetchAPI(`/iot/telemetry?limit=${limit}`),
    getAlerts: (resolved?: boolean, limit = 50) => 
      fetchAPI(`/iot/alerts?${resolved !== undefined ? 'resolved=' + resolved + '&' : ''}limit=${limit}`),
    resolveAlert: (id: number) => fetchAPI(`/iot/alerts/${id}/resolve`, { method: 'POST' }),
    getSimulationStatus: () => fetchAPI('/iot/simulation/status'),
    startSimulation: () => fetchAPI('/iot/simulation/start', { method: 'POST' }),
    stopSimulation: () => fetchAPI('/iot/simulation/stop', { method: 'POST' }),
    pauseSimulation: () => fetchAPI('/iot/simulation/pause', { method: 'POST' }),
    changeSimulationSpeed: (multiplier: number) => fetchAPI('/iot/simulation/speed', { method: 'POST', body: JSON.stringify({ multiplier }) }),
    startReplayRecording: (sessionId: number) => fetchAPI('/iot/replay/start', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) }),
    stopReplayRecording: () => fetchAPI('/iot/replay/stop', { method: 'POST' }),
    playSession: (sessionId: number) => fetchAPI(`/iot/replay/play/${sessionId}`, { method: 'POST' }),
    stopPlayback: () => fetchAPI('/iot/replay/play/stop', { method: 'POST' }),
    getStatistics: () => fetchAPI('/iot/statistics'),
  },
  predictive: {
    sweep: () => fetchAPI('/predictive-center/sweep', { method: 'POST' }),
    getPredictions: (type?: string, risk?: string) => {
      const params = new URLSearchParams();
      if (type) params.append('prediction_type', type);
      if (risk) params.append('risk_level', risk);
      const queryStr = params.toString();
      return fetchAPI(`/predictive-center/predictions${queryStr ? '?' + queryStr : ''}`);
    },
    getSuppliers: () => fetchAPI('/predictive-center/suppliers'),
    getInventory: () => fetchAPI('/predictive-center/inventory'),
    getFinancials: () => fetchAPI('/predictive-center/financials'),
    getPromotions: () => fetchAPI('/predictive-center/promotions'),
    getExpiry: () => fetchAPI('/predictive-center/expiry'),
    getWarehouse: () => fetchAPI('/predictive-center/warehouse'),
    triggerWhatIf: (data: any) => fetchAPI('/predictive-center/what-if', { method: 'POST', body: JSON.stringify(data) }),
    getWhatIfScenarios: () => fetchAPI('/predictive-center/what-if/scenarios'),
    submitFeedback: (data: { prediction_id: number; is_accurate: boolean; actual_value: number; user_comments?: string }) => 
      fetchAPI('/predictive-center/feedback', { method: 'POST', body: JSON.stringify(data) }),
    getStatistics: () => fetchAPI('/predictive-center/statistics'),
    getRiskHeatmap: () => fetchAPI('/predictive-center/risk-heatmap'),
    getTimeline: () => fetchAPI('/predictive-center/timeline'),
  },
  enterprise: {
    getDashboard: () => fetchAPI('/enterprise/dashboard'),
    getHealth: () => fetchAPI('/enterprise/health'),
    getTimeline: (search?: string, priority?: string, limit = 100) => {
      const params = new URLSearchParams();
      if (search) params.append('search', search);
      if (priority) params.append('priority', priority);
      params.append('limit', String(limit));
      return fetchAPI(`/enterprise/timeline?${params.toString()}`);
    },
    search: (query: string) => fetchAPI(`/enterprise/search?query=${encodeURIComponent(query)}`),
    getNotifications: (status?: string, limit = 100) => {
      const params = new URLSearchParams();
      if (status) params.append('status', status);
      params.append('limit', String(limit));
      return fetchAPI(`/enterprise/notifications?${params.toString()}`);
    },
    updateNotificationStatus: (id: number, status: string) => 
      fetchAPI(`/enterprise/notifications/${id}/status?status=${status}`, { method: 'PUT' }),
    getActivity: (limit = 50) => fetchAPI(`/enterprise/activity?limit=${limit}`),
    getReadiness: () => fetchAPI('/enterprise/readiness'),
    getKnowledgeGraph: () => fetchAPI('/enterprise/knowledge-graph'),
    getAgentPerformance: () => fetchAPI('/enterprise/agent-performance'),
    getDataQuality: () => fetchAPI('/enterprise/data-quality'),
    getAudit: (limit = 100) => fetchAPI(`/enterprise/audit?limit=${limit}`),
    rebuildIndex: () => fetchAPI('/enterprise/rebuild-index', { method: 'POST' }),
  },
  network: {
    getDashboard: () => fetchAPI('/network/dashboard'),
    getWarehouses: () => fetchAPI('/network/warehouses'),
    getTransfers: () => fetchAPI('/network/transfers'),
    createTransfer: (data: { source_warehouse_id?: number; destination_warehouse_id: number; product_id: number; quantity: number; requested_by: string; urgency?: string }) => 
      fetchAPI('/network/transfer', { method: 'POST', body: JSON.stringify(data) }),
    updateTransferStatus: (id: number, data: { status: string; approved_by?: string }) => 
      fetchAPI(`/network/transfer/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    getStatistics: () => fetchAPI('/network/statistics'),
    getOptimization: () => fetchAPI('/network/optimization'),
    getRisk: () => fetchAPI('/network/risk'),
    getPerformance: () => fetchAPI('/network/performance'),
    getHealth: () => fetchAPI('/network/health'),
  },
  
  business: {
    getDashboard: () => fetchAPI('/business/dashboard'),
    getCEODashboard: () => fetchAPI('/business/dashboard/ceo'),
    getCFODashboard: () => fetchAPI('/business/dashboard/cfo'),
    getCOODashboard: () => fetchAPI('/business/dashboard/coo'),
    getSupplyChainDashboard: () => fetchAPI('/business/dashboard/supply-chain'),
    getKPIs: () => fetchAPI('/business/kpis'),
    getFinancial: (period?: string) => fetchAPI(`/business/financial${period ? `?period=${period}` : ''}`),
    getReports: (type?: string) => fetchAPI(`/business/reports${type ? `?report_type=${type}` : ''}`),
    generateReport: (type?: string) => fetchAPI(`/business/generate-report${type ? `?report_type=${type}` : ''}`, { method: 'POST' }),
    getScorecards: () => fetchAPI('/business/scorecards'),
    getInsights: () => fetchAPI('/business/insights'),
    getBenchmark: () => fetchAPI('/business/benchmark'),
    getSustainability: () => fetchAPI('/business/sustainability'),
    getAlerts: (severity?: string) => fetchAPI(`/business/alerts${severity ? `?severity=${severity}` : ''}`),
    getCostOptimization: () => fetchAPI('/business/cost-optimization'),
    getRevenueOptimization: () => fetchAPI('/business/revenue-optimization'),
    getBoardMeeting: (type?: string) => fetchAPI(`/business/board-meeting${type ? `?meeting_type=${type}` : ''}`),
    queryExecutiveAI: (q: string) => fetchAPI(`/business/query?q=${encodeURIComponent(q)}`),
  }
};

// ==================== TASK 6: TYPE SAFETY & RUNTIME HARDENING ====================
// Type inferences based on api_base structure.
export type ApiStructure = typeof api_base;

// Deep Proxy to prevent "is not a function" runtime crashes if a component calls an undefined method.
function createSafeApi<T extends object>(obj: T, path = 'api'): T {
  return new Proxy(obj, {
    get(target: any, prop: string | symbol) {
      if (prop in target) {
        const val = target[prop];
        if (typeof val === 'object' && val !== null) {
          return createSafeApi(val, `${path}.${String(prop)}`);
        }
        return val;
      }
      
      // Ignore React internals and symbols
      if (typeof prop === 'symbol' || prop === '$$typeof' || prop === 'then') {
        return undefined;
      }

      // If a method is called that doesn't exist, safely intercept it.
      console.warn(`[API HARDENING] Attempted to access undefined property: ${path}.${String(prop)}`);
      return async (...args: any[]) => {
        console.error(`[API HARDENING] Fallback executed. ${path}.${String(prop)} is not a function.`);
        throw new Error(`API method ${path}.${String(prop)} is currently unavailable.`);
      };
    }
  });
}

export const api = createSafeApi(api_base);
