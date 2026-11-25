'use client';

import { useState, type FormEvent } from 'react';
import Link from 'next/link';

export function RecoveryForm({ mode }: { mode: 'request' | 'reset' }) {
  const reset = mode === 'reset';
  const [busy, setBusy] = useState(false);
  const [complete, setComplete] = useState(false);
  const [feedback, setFeedback] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const fields = new FormData(event.currentTarget);
    const token = reset ? new URLSearchParams(window.location.hash.slice(1)).get('token') : null;
    if (reset && (!token || fields.get('password') !== fields.get('confirm'))) {
      setFeedback(token ? 'Enter the same password in both fields.' : 'Open the reset link from your email.');
      return;
    }
    setBusy(true);
    setFeedback('');
    try {
      const response = await fetch(reset ? '/service/auth/reset' : '/service/auth/recovery', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(reset ? { token, password: fields.get('password') } : { email: fields.get('email') }),
        signal: AbortSignal.timeout(12000),
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(typeof error.detail === 'string' ? error.detail : 'Check your details and try again.');
      }
      if (reset) window.history.replaceState(null, '', window.location.pathname);
      setComplete(true);
      setFeedback(reset ? 'Your password was updated. Sign in with your new password.'
        : 'If this email is registered, you’ll receive a password reset link shortly.');
    } catch (error) {
      setFeedback(error instanceof Error && error.name !== 'TimeoutError' ? error.message : 'The request could not be confirmed. Try again shortly.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="ns-form" onSubmit={submit} aria-busy={busy}>
      {!complete && (reset ? <>
        <label>New password<input name="password" type="password" autoComplete="new-password" minLength={12} maxLength={72} required /></label>
        <label>Confirm password<input name="confirm" type="password" autoComplete="new-password" minLength={12} maxLength={72} required /></label>
      </> : <label>Email address<input name="email" type="email" autoComplete="email" maxLength={254} required /></label>)}
      {!complete && <button className="ns-button ns-button-primary" disabled={busy} type="submit">{busy ? 'Please wait…' : reset ? 'Update password' : 'Email a reset link'}</button>}
      <p className="ns-form-status" data-failed={Boolean(feedback) && !complete} role="status">{feedback}</p>
      <Link href="/login">Back to sign in</Link>
    </form>
  );
}
