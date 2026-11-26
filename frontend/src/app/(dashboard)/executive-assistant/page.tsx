'use client';

import { useState } from 'react';
import type { FormEvent } from 'react';
import { ChevronDown, Download, FileText, RefreshCw } from 'lucide-react';
import { WarehouseChat } from '@/components/assistant/warehouse-chat';
import { api } from '@/lib/api';
import { apiBaseUrl } from '../../../lib/api-origin';

type Report = {
  id: number;
  report_name: string;
  generated_by: string;
  file_path: string;
};

export default function ExecutiveAssistant() {
  const [reports, setReports] = useState<Report[]>([]);
  const [reportType, setReportType] = useState('Inventory');
  const [fileFormat, setFileFormat] = useState('PDF');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [generating, setGenerating] = useState(false);
  const [reportError, setReportError] = useState('');

  async function refreshReports() {
    setReportError('');
    try {
      setReports(await api.assistant.reports() || []);
    } catch {
      setReportError('Report history is temporarily unavailable.');
    }
  }

  async function generateReport(event: FormEvent) {
    event.preventDefault();
    setGenerating(true);
    setReportError('');
    try {
      const dates = reportType === 'Financial' ? { start_date: startDate, end_date: endDate } : undefined;
      await api.assistant.generateReport(reportType, fileFormat, dates);
      await refreshReports();
    } catch (error) {
      setReportError(error instanceof Error ? error.message : 'The report could not be generated.');
    } finally {
      setGenerating(false);
    }
  }

  async function downloadReport(report: Report) {
    setReportError('');
    try {
      const response = await fetch(apiBaseUrl() + '/ai/reports/download/' + report.id, {
        cache: 'no-store',
        credentials: 'same-origin',
      });
      if (!response.ok) throw new Error('Download failed');
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = report.file_path;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setReportError('The report could not be downloaded. Please try again.');
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <WarehouseChat />
      <details
        onToggle={event => {
          if (event.currentTarget.open) void refreshReports();
        }}
        className="group rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)]"
      >
        <summary className="flex cursor-pointer list-none items-center gap-2 px-4 py-3 text-sm font-semibold">
          <FileText size={16} aria-hidden="true" className="text-[var(--primary-purple)]" />
          Reports
          <ChevronDown size={16} aria-hidden="true" className="ml-auto transition-transform group-open:rotate-180" />
        </summary>
        <div className="grid gap-5 border-t border-[var(--border-app)] p-4 sm:grid-cols-2">
          <form onSubmit={generateReport} className="space-y-2">
            <label htmlFor="report-type" className="block text-sm">Report type</label>
            <select
              id="report-type"
              value={reportType}
              onChange={event => setReportType(event.target.value)}
              className="w-full rounded-lg border border-[var(--border-app)] bg-[var(--bg-input)] px-3 py-2 text-sm"
            >
              <option value="Inventory">Inventory</option>
              <option value="Financial">Financial</option>
            </select>
            {reportType === 'Financial' && (
              <div className="grid gap-2 sm:grid-cols-2">
                <label className="min-w-0 text-sm">Start date
                  <input type="date" required value={startDate} max={endDate || undefined} onChange={event => setStartDate(event.target.value)}
                    className="mt-1 block w-full min-w-0 rounded-lg border border-[var(--border-app)] bg-[var(--bg-input)] px-2 py-2" />
                </label>
                <label className="min-w-0 text-sm">End date
                  <input type="date" required value={endDate} min={startDate || undefined} onChange={event => setEndDate(event.target.value)}
                    className="mt-1 block w-full min-w-0 rounded-lg border border-[var(--border-app)] bg-[var(--bg-input)] px-2 py-2" />
                </label>
              </div>
            )}
            <label htmlFor="report-format" className="block text-sm">Export file format</label>
            <select
              id="report-format"
              value={fileFormat}
              onChange={event => setFileFormat(event.target.value)}
              className="w-full rounded-lg border border-[var(--border-app)] bg-[var(--bg-input)] px-3 py-2 text-sm"
            >
              <option value="PDF">PDF</option>
              <option value="EXCEL">Excel (.xlsx)</option>
              <option value="CSV">CSV</option>
            </select>
            <button type="submit" disabled={generating} className="rounded-lg bg-[var(--btn-primary)] px-3 py-2 text-sm font-medium text-white disabled:opacity-50">
              {generating ? 'Generating report…' : 'Generate report'}
            </button>
          </form>
          <div className="min-w-0">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-semibold">Report history</h3>
              <button onClick={() => void refreshReports()} aria-label="Refresh reports" className="rounded-md p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]">
                <RefreshCw size={15} aria-hidden="true" />
              </button>
            </div>
            {reports.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)]">No reports yet.</p>
            ) : (
              <ul className="max-h-56 space-y-2 overflow-y-auto">
                {reports.map(report => (
                  <li key={report.id}>
                    <button onClick={() => void downloadReport(report)} className="flex w-full items-center gap-2 rounded-lg border border-[var(--border-app)] px-3 py-2 text-left text-sm hover:bg-[var(--bg-hover)]">
                      <Download size={15} aria-hidden="true" className="shrink-0 text-[var(--primary-purple)]" />
                      <span className="min-w-0 wrap-anywhere">{report.report_name} · {report.file_path.split('.').pop()?.toUpperCase()}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          {reportError && <p role="alert" className="text-sm text-[var(--state-error)] sm:col-span-2">{reportError}</p>}
        </div>
      </details>
    </div>
  );
}
