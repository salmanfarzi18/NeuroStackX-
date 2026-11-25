'use client';

import { useState, type FormEvent } from 'react';
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';
import { apiBaseUrl } from '../../lib/api-origin';

export function InquiryForm({ purpose }: { purpose: 'contact' | 'demo' }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ message: string; failed: boolean } | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const fields = new FormData(form);
    setBusy(true);
    setResult(null);
    try {
      const response = await fetch(`${apiBaseUrl()}/public/inquiries`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          purpose, name: fields.get('name'), email: fields.get('email'),
          organization: fields.get('organization'), message: fields.get('message'),
          consent: fields.get('consent') === 'on',
        }),
        signal: AbortSignal.timeout(12000),
      });
      if (!response.ok) {
        const message = response.status === 422 ? 'Please check your name, email, and message and try again.'
          : response.status === 429 ? 'You’ve sent several requests. Please wait a few minutes and try again.'
          : 'We couldn’t save your request. Your details are still here so you can try again.';
        setResult({ message, failed: true });
        return;
      }
      const receipt: { reference?: string } = await response.json();
      if (response.status !== 201 || !receipt.reference) throw new Error('Missing inquiry receipt');
      form.reset();
      setResult({ message: `Your request was received. Reference: ${receipt.reference}`, failed: false });
    } catch {
      setResult({ message: 'We couldn’t confirm receipt. Your details are still here so you can try again.', failed: true });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="ns-form" onSubmit={submit} aria-busy={busy}>
      <label>Full name<input name="name" autoComplete="name" minLength={2} maxLength={100} required /></label>
      <label>Work email<input name="email" type="email" autoComplete="email" maxLength={254} required /></label>
      <label>Organization (optional)<input name="organization" autoComplete="organization" maxLength={160} /></label>
      <label>{purpose === 'demo' ? 'What would you like to explore?' : 'How can we help?'}<textarea name="message" minLength={10} maxLength={2000} required /></label>
      <label className="ns-checkbox"><input name="consent" type="checkbox" required /><span>I agree to be contacted about this request. <Link href="/privacy">Privacy information</Link></span></label>
      <button className="ns-button ns-button-primary" type="submit" disabled={busy}>{busy ? 'Sending…' : purpose === 'demo' ? 'Request a demo' : 'Send message'}<ArrowRight size={18} /></button>
      <p className="ns-form-status" data-failed={result?.failed} role="status">{result?.message}</p>
    </form>
  );
}
