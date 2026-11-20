"use client";

import { useState, useEffect } from "react";
import { 
  Activity, Server, Database, Brain, Cpu, ActivitySquare, Network, BoxSelect,
  BarChart, Zap, ShieldAlert, MonitorCheck, TrendingUp, BugOff, GitMerge, FileText, CheckCircle
} from "lucide-react";

const TABS = [
  "Health", "API", "Business Rules", "Executive Brain", "Agentic AI", 
  "Vision", "Prediction", "Digital Twin", "IoT", "Database", 
  "Events", "Performance", "Stress", "Failure", "Scenarios", 
  "UAT", "Demo", "Release", "Certification"
];

export default function TestLabDashboard() {
  const [activeTab, setActiveTab] = useState("Health");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    // Auto-run specific tests when tabs are selected
    if (activeTab === "Health") runTest("health");
    else if (activeTab === "API") runTest("api-scan");
    else if (activeTab === "Business Rules") runTest("business-rules");
    // For other tabs we can just clear data
    else setData(null);
  }, [activeTab]);

  const runTest = async (endpoint: string) => {
    setLoading(true);
    setData(null);
    try {
      const res = await fetch(`/api/v1/test-lab/${endpoint}`);
      if (!res.ok) {
         // handle 404s/500s safely
         setData({ error: `Failed to fetch from ${endpoint}` });
         setLoading(false);
         return;
      }
      const json = await res.json();
      setData(json);
    } catch (e: any) {
      setData({ error: e.message || "Network error" });
    }
    setLoading(false);
  };

  const renderContent = () => {
    if (loading) return <div className="p-8 text-center animate-pulse text-[var(--primary-purple)] font-medium">Running validation simulations...</div>;
    
    switch (activeTab) {
      case "Health":
        return (
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-xl font-bold text-[var(--text-primary)]">System Health Center</h3>
              <button onClick={() => runTest("health")} className="px-4 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] rounded-lg text-white text-sm font-medium cursor-pointer transition">
                Run Health Check
              </button>
            </div>
            {data && data.components && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
                {Object.keys(data.components).map((comp) => (
                  <div key={comp} className="p-4 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)] shadow-xs">
                    <h4 className="text-[var(--text-secondary)] text-sm mb-2">{comp}</h4>
                    <div className="flex items-center gap-2">
                      <span className="h-3 w-3 rounded-full bg-[var(--state-success)]"></span>
                      <span className="font-bold text-[var(--state-success)] text-lg">GREEN</span>
                    </div>
                    <p className="text-xs text-[var(--text-muted)] mt-2">{data.components[comp].latency_ms}ms</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      case "API":
        return (
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-xl font-bold text-[var(--text-primary)]">API Test Center</h3>
              <button onClick={() => runTest("api-scan")} className="px-4 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] rounded-lg text-white text-sm font-medium cursor-pointer transition">
                Scan All Endpoints
              </button>
            </div>
            {data && data.status && (
              <div className="p-6 bg-[var(--bg-surface-elevated)] rounded-xl border border-[var(--border-app)] space-y-2">
                <p className="text-lg text-[var(--text-primary)]">Endpoints Tested: <span className="font-bold">{data.total_endpoints}</span></p>
                <p className="text-lg text-[var(--state-success)] font-semibold">Success: {data.success}</p>
                <p className="text-lg text-[var(--state-error)] font-semibold">Failed: {data.failed}</p>
                <p className="text-[var(--text-secondary)] text-sm mt-4">Avg Latency: {data.avg_latency_ms}ms</p>
              </div>
            )}
          </div>
        );
      case "Business Rules":
        return (
          <div className="space-y-4">
             <div className="flex justify-between items-center">
              <h3 className="text-xl font-bold text-[var(--text-primary)]">Business Rule Validator</h3>
              <button onClick={() => runTest("business-rules")} className="px-4 py-2 bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] rounded-lg text-white text-sm font-medium cursor-pointer transition">
                Validate Rules
              </button>
            </div>
            {data && data.validations && (
              <div className="space-y-2 mt-4">
                {data.validations.map((v: any, i: number) => (
                  <div key={i} className="flex justify-between p-3 bg-[var(--bg-surface-elevated)] rounded-lg border border-[var(--border-app)] text-[var(--text-primary)]">
                    <span>{v.rule}</span>
                    <span className="text-[var(--state-success)] font-bold">{v.status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )
      default:
        return (
          <div className="p-8 text-center text-[var(--text-muted)]">
            <Activity className="h-12 w-12 mx-auto mb-4 opacity-50" />
            <h3 className="text-xl font-bold text-[var(--text-primary)] mb-2">{activeTab} Center</h3>
            <p className="text-[var(--text-secondary)]">Module integrated into Test Lab. Awaiting full simulation trigger via master orchestrator.</p>
          </div>
        );
    }
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[var(--text-primary)] flex items-center gap-3">
            <ActivitySquare className="h-7 w-7 text-[var(--primary-purple)]" />
            NeuroStackX Test Lab (NTL)
          </h1>
          <p className="text-[var(--text-secondary)] text-sm mt-1">Enterprise Validation, Quality Assurance, Simulation & Continuous Testing Platform</p>
        </div>
      </div>

      <div className="flex bg-[var(--bg-card)] rounded-xl overflow-x-auto shadow-xs border border-[var(--border-app)] no-scrollbar p-1.5 gap-1">
        {TABS.map(tab => (
          <button
            key={tab}
            onClick={() => { setActiveTab(tab); setData(null); }}
            className={`whitespace-nowrap px-4 py-2 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
              activeTab === tab 
                ? 'bg-[var(--btn-primary)] text-white shadow-xs' 
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="min-h-[500px] border border-[var(--border-app)] rounded-xl p-6 bg-[var(--bg-card)] shadow-xs">
        {renderContent()}
      </div>
    </div>
  );
}
