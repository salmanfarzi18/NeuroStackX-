'use client';

import { useEffect, useState } from 'react';

type Inquiry = {
  reference: string;
  purpose: 'contact' | 'demo';
  name: string;
  email: string;
  organization: string | null;
  message: string;
  created_at: string;
};

const PAGE_SIZE = 20;

export default function InquiriesPage() {
  const [offset, setOffset] = useState(0);
  const [filter, setFilter] = useState('');
  const [result, setResult] = useState<{ items: Inquiry[]; has_more: boolean } | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams({ offset: String(offset), limit: String(PAGE_SIZE) });
    if (filter) params.set('purpose', filter);
    fetch('/service/public/inquiries?' + params, { cache: 'no-store', signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error('Inquiry list unavailable');
        setResult(await response.json());
      })
      .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => controller.abort();
  }, [offset, filter]);

  function navigate(nextOffset: number, nextFilter: string) {
    if (offset === nextOffset && filter === nextFilter) return;
    setResult(null);
    setFailed(false);
    setOffset(nextOffset);
    setFilter(nextFilter);
  }

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div><h2 className="text-2xl font-semibold">Website inquiries</h2><p className="text-sm text-[var(--text-secondary)]">Messages and demo requests submitted through the public site.</p></div>
        <label className="text-sm">Request type <select className="ml-2 rounded border border-[var(--border-app)] bg-[var(--bg-card)] p-2" value={filter} onChange={event => navigate(0, event.target.value)}>
          <option value="">All requests</option><option value="demo">Demo</option><option value="contact">Contact</option>
        </select></label>
      </div>
      {!result && <p role="status">{failed ? 'The inquiry list is unavailable. Check that you have administrator access and try reloading.' : 'Loading inquiries…'}</p>}
      {result?.items.length === 0 && <p>No inquiries have been submitted for this view.</p>}
      {result?.items.map(item => (
        <article key={item.reference} className="space-y-2 rounded-lg border border-[var(--border-app)] bg-[var(--bg-card)] p-4">
          <p className="text-sm text-[var(--text-secondary)] capitalize">{item.purpose} · {new Date(item.created_at + (item.created_at.endsWith('Z') ? '' : 'Z')).toLocaleString()}</p>
          <h3 className="break-words font-semibold">{item.name}{item.organization && ` · ${item.organization}`}</h3>
          <p className="whitespace-pre-wrap break-words text-sm">{item.message}</p>
          <a className="break-all text-sm underline" href={'mailto:' + encodeURIComponent(item.email)}>{item.email}</a>
          <p className="break-all text-xs text-[var(--text-secondary)]">{item.reference}</p>
        </article>
      ))}
      {result && (offset > 0 || result.has_more) && (
        <nav aria-label="Inquiry pages" className="flex gap-4">
          <button className="rounded border border-[var(--border-app)] px-3 py-2 disabled:opacity-40" disabled={offset === 0} type="button" onClick={() => navigate(offset - PAGE_SIZE, filter)}>Previous</button>
          <button className="rounded border border-[var(--border-app)] px-3 py-2 disabled:opacity-40" disabled={!result.has_more} type="button" onClick={() => navigate(offset + PAGE_SIZE, filter)}>Next</button>
        </nav>
      )}
    </section>
  );
}
