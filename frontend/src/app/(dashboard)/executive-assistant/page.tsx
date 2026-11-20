'use client';

import { useState, useEffect, useRef } from 'react';
import { api } from '@/lib/api';
import { useAuthStore } from '../../../store/auth';
import { 
  Send, BrainCircuit, Activity, FileText, Download, Info, RefreshCw, HelpCircle, User
} from 'lucide-react';

export default function ExecutiveAssistant() {
  const [messages, setMessages] = useState<any[]>([
    {
      role: 'assistant',
      text: "Hello! I am your NeuroStackX Executive AI Assistant. Ask me anything about inventory stock levels, active forecasting trends, supplier cost efficiency, or procurement plans. For example:\n- 'Why was Rice reordered?'\n- 'What is our current Warehouse Intelligence Score?'\n- 'Show active cost saving opportunities'",
      confidence: 1.0,
      sources: ['Knowledge Base'],
      provider: 'System default'
    }
  ]);
  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [summary, setSummary] = useState<any | null>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [reportType, setReportType] = useState('Inventory');
  const [fileFormat, setFileFormat] = useState('PDF');
  
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchSummary();
    fetchReports();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const fetchSummary = async () => {
    try {
      const data = await api.assistant.executiveSummary();
      setSummary(data);
    } catch (e: any) {
      console.warn(e.message || e);
    }
  };

  const fetchReports = async () => {
    try {
      const data = await api.assistant.reports();
      setReports(data || []);
    } catch (e: any) {
      console.warn(e.message || e);
    }
  };

  const handleSend = async (textToSend?: string) => {
    const queryText = textToSend || inputText;
    if (!queryText.trim()) return;

    if (!textToSend) {
      setInputText('');
    }

    setMessages(prev => [...prev, { role: 'user', text: queryText }]);
    setSending(true);

    try {
      const response = await api.assistant.chat(queryText);
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: response.text,
        confidence: response.confidence_score,
        sources: response.sources,
        provider: response.provider
      }]);
    } catch (e: any) {
      console.warn(e.message || e);
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: 'Error communicating with AI assistant. Make sure the backend server is running and the database migration is complete.',
        confidence: 0.0,
        sources: ['Error Handler'],
        provider: 'System error fallback'
      }]);
    } finally {
      setSending(false);
    }
  };

  const handleGenerateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setGeneratingReport(true);
    try {
      await api.assistant.generateReport(reportType, fileFormat);
      await fetchReports();
    } catch (e: any) {
      alert(`Report Generation Failed: ${e.message}`);
    } finally {
      setGeneratingReport(false);
    }
  };

  const handleDownload = async (id: number, name: string) => {
    try {
      const token = useAuthStore.getState().token;
      const apiBaseUrl = typeof window !== 'undefined' 
        ? `http://${window.location.hostname}:8000/api` 
        : 'http://127.0.0.1:8000/api';
      
      const response = await fetch(`${apiBaseUrl}/ai/reports/download/${id}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) {
        throw new Error('Failed to download report file from server');
      }
      
      const reportItem = reports.find((r) => r.id === id);
      const ext = reportItem?.file_path ? reportItem.file_path.split('.').pop() : 'pdf';
      const downloadName = name.endsWith(`.${ext}`) ? name : `${name}.${ext}`;
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = downloadName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e: any) {
      console.warn(e.message || e);
      alert(`Download failed: ${e.message}`);
    }
  };

  const suggestedQuestions = [
    "Why was Rice reordered?",
    "Give me an executive summary of current warehouse stock",
    "Explain the risk levels for cooking oil",
    "List generated procurement plans"
  ];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:h-[calc(100vh-8rem)]">
      
      {/* LEFT 2 COLS: CHAT WORKSPACE */}
      <div className="lg:col-span-2 flex flex-col glass-card overflow-hidden h-[600px] lg:h-full">
        <div className="px-6 py-4 border-b border-[var(--border-subtle)] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border border-[var(--primary-purple)]/20 rounded-xl">
              <BrainCircuit size={20} />
            </div>
            <div>
              <h2 className="font-bold text-[var(--text-primary)] text-base">NeuroStackX AI Assistant</h2>
              <p className="text-xs text-[var(--text-secondary)]">Generative RAG Engine grounded in real-time warehouse data</p>
            </div>
          </div>
          <button 
            onClick={() => setMessages([messages[0]])}
            className="text-xs font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--bg-surface-elevated)] hover:bg-[var(--bg-hover)] border border-[var(--border-app)] px-3 py-1.5 rounded-xl transition-all cursor-pointer"
          >
            Clear History
          </button>
        </div>

        {/* CHAT MESSAGES SCROLL AREA */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((m, i) => (
            <div 
              key={i} 
              className={`flex gap-3.5 max-w-[85%] ${m.role === 'user' ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}
            >
              <div className={`p-2.5 rounded-xl h-fit shrink-0 ${
                m.role === 'user' ? 'bg-[var(--btn-primary)] text-white' : 'bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] text-[var(--primary-purple)]'
              }`}>
                {m.role === 'user' ? <User size={16} /> : <BrainCircuit size={16} />}
              </div>
              
              <div className="space-y-2">
                <div className={`p-4 rounded-2xl text-xs leading-relaxed ${
                  m.role === 'user' 
                    ? 'bg-[var(--btn-primary)] text-white rounded-tr-none shadow-xs' 
                    : 'bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-tl-none'
                }`}>
                  <p className="whitespace-pre-wrap">{m.text}</p>
                </div>

                {m.role === 'assistant' && (
                  <div className="flex flex-wrap items-center gap-3 px-1 text-[11px]">
                    {m.confidence > 0 && (
                      <span className="text-[var(--text-secondary)] flex items-center gap-1 font-medium bg-[var(--bg-surface-elevated)] px-2 py-0.5 rounded-lg border border-[var(--border-app)]">
                        Confidence Score: 
                        <span className="text-[var(--primary-purple)] font-bold">{Math.round(m.confidence * 100)}%</span>
                      </span>
                    )}
                    {m.sources && m.sources.length > 0 && (
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <span className="text-[var(--text-muted)]">Sources:</span>
                        <div className="flex gap-1.5 flex-wrap">
                          {m.sources.map((src: string, j: number) => (
                            <span 
                              key={j} 
                              className="px-2 py-0.5 bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] rounded-lg border border-[var(--border-app)] hover:text-[var(--text-primary)] transition-colors cursor-help inline-flex items-center gap-1"
                              title="Verified grounding source"
                            >
                              <Info size={10} />
                              {src}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}

          {sending && (
            <div className="flex gap-3.5 max-w-[85%] mr-auto items-center">
              <div className="p-2.5 rounded-xl bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] text-[var(--primary-purple)] animate-pulse">
                <BrainCircuit size={16} />
              </div>
              <div className="flex gap-1.5 items-center bg-[var(--bg-surface-elevated)] p-3.5 rounded-2xl rounded-tl-none border border-[var(--border-app)]">
                <div className="w-2 h-2 bg-[var(--primary-purple)] rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-2 h-2 bg-[var(--primary-purple)] rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-2 h-2 bg-[var(--primary-purple)] rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          )}
          
          <div ref={chatEndRef} />
        </div>

        {/* INPUT FORM & RECOMMENDED CHAT PILLS */}
        <div className="p-4 border-t border-[var(--border-subtle)] bg-[var(--bg-surface-elevated)] space-y-3">
          <div className="flex flex-wrap gap-2 items-center">
            <span className="text-[11px] font-semibold text-[var(--text-muted)] flex items-center gap-1">
              <HelpCircle size={12} /> Suggested:
            </span>
            {suggestedQuestions.map((q, idx) => (
              <button
                key={idx}
                onClick={() => handleSend(q)}
                disabled={sending}
                className="px-2.5 py-1 text-[11px] font-medium bg-[var(--bg-card)] hover:bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--primary-purple)] rounded-full transition-all cursor-pointer"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={inputText}
              onChange={e => setInputText(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSend()}
              disabled={sending}
              placeholder="Ask NSX Assistant about products, safety stock, cost variance, or supplier risks..."
              className="flex-1 bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-4 py-2.5 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] focus:outline-none focus:border-[var(--border-focus)] transition-colors"
            />
            <button
              onClick={() => handleSend()}
              disabled={sending || !inputText.trim()}
              aria-label="Send message"
              className="p-2.5 px-4 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-40 text-white rounded-xl transition-all cursor-pointer"
            >
              <Send size={16} />
            </button>
          </div>
        </div>
      </div>

      {/* RIGHT 1 COL: REPORT GENERATION & KPI WORKSPACE */}
      <div className="space-y-6 h-full flex flex-col overflow-y-auto">
        
        {/* EXECUTIVE REPORT GENERATOR */}
        <div className="glass-card p-6 space-y-4">
          <h3 className="font-bold text-[var(--text-primary)] text-sm flex items-center gap-2">
            <FileText className="text-[var(--primary-purple)]" size={18} />
            Executive Report Center
          </h3>
          <p className="text-xs text-[var(--text-secondary)]">Generate and export fully detailed PDF, Excel, or CSV report sheets.</p>
          
          <form onSubmit={handleGenerateReport} className="space-y-3">
            <div>
              <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-1">Report Data Scope</label>
              <select 
                value={reportType}
                onChange={e => setReportType(e.target.value)}
                className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
              >
                <option value="Inventory">Inventory Health & SKU Levels</option>
                <option value="Cost">Supplier Cost Recommendations</option>
                <option value="Risk">Risk Assessments & Mitigations</option>
                <option value="Procurement">Procurement Plans & Savings</option>
              </select>
            </div>
            
            <div>
              <label className="block text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider mb-1">Export File Format</label>
              <select 
                value={fileFormat}
                onChange={e => setFileFormat(e.target.value)}
                className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--border-focus)]"
              >
                <option value="PDF">Portable Document Format (PDF)</option>
                <option value="EXCEL">Microsoft Excel Sheet (XLSX)</option>
                <option value="CSV">Comma Separated Values (CSV)</option>
              </select>
            </div>

            <button
              type="submit"
              disabled={generatingReport}
              className="w-full py-2.5 bg-[var(--btn-primary)] hover:opacity-90 disabled:opacity-50 text-white font-bold rounded-xl transition-all flex items-center justify-center gap-2 text-xs cursor-pointer shadow-sm"
            >
              {generatingReport ? <Activity size={16} className="animate-spin" /> : <FileText size={16} />}
              {generatingReport ? 'Generating Report...' : 'Generate & Export Report'}
            </button>
          </form>
        </div>

        {/* REPORT DOWNLOAD ARCHIVE */}
        <div className="glass-card p-6 flex-1 flex flex-col min-h-[280px]">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-[var(--text-primary)] text-sm flex items-center gap-2">
              <Download className="text-[var(--state-success)]" size={16} />
              Exported Report History
            </h3>
            <button 
              onClick={fetchReports}
              aria-label="Refresh reports"
              className="p-1.5 hover:bg-[var(--bg-hover)] rounded-lg text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors cursor-pointer"
            >
              <RefreshCw size={14} />
            </button>
          </div>
          
          <div className="flex-1 overflow-y-auto space-y-2 max-h-[350px] pr-1">
            {reports.length === 0 ? (
              <p className="text-[var(--text-muted)] text-center py-8 text-xs">No exported reports found. Use the generator above.</p>
            ) : (
              reports.map((rep) => (
                <div key={rep.id} className="p-3 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl flex items-center justify-between hover:border-[var(--primary-purple)]/40 transition-colors">
                  <div className="space-y-0.5 min-w-0 pr-2">
                    <div className="text-xs font-semibold text-[var(--text-primary)] truncate" title={rep.report_name}>
                      {rep.report_name}
                    </div>
                    <div className="text-[11px] text-[var(--text-secondary)]">
                      Format: <span className="text-[var(--primary-purple)] font-bold uppercase">{rep.file_path.split('.').pop()}</span> | By {rep.generated_by}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDownload(rep.id, rep.report_name)}
                    className="p-2 bg-[var(--state-success-bg)] hover:opacity-80 text-[var(--state-success)] border border-[var(--state-success-border)] rounded-lg transition-all cursor-pointer shrink-0"
                    title="Download file"
                    aria-label={`Download ${rep.report_name}`}
                  >
                    <Download size={14} />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
        
      </div>
    </div>
  );
}
