'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowRight } from 'lucide-react';
import { api } from '../../lib/api';

export function SignInForm() {
  const router = useRouter();
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    try {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
    } catch {
      // Restricted browsers may disable local storage.
    }
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const values = new FormData(event.currentTarget);
    setError('');
    setBusy(true);
    try {
      await api.auth.login(String(values.get('username')), String(values.get('password')));
      router.replace('/dashboard');
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-in failed. Please try again.');
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} aria-busy={busy}>
      <div><label htmlFor="ns-username">Email or username</label><input id="ns-username" name="username" type="text" autoComplete="username" maxLength={254} required /></div>
      <div>
        <label htmlFor="ns-password">Password</label>
        <div className="ns-password">
          <input id="ns-password" name="password" type={visible ? 'text' : 'password'} autoComplete="current-password" maxLength={72} required />
          <button type="button" aria-controls="ns-password" aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? 'Hide' : 'Show'}</button>
        </div>
      </div>
      {error && <p role="alert" className="ns-access-error">{error}</p>}
      <button className="ns-button ns-button-primary" type="submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}<ArrowRight size={18}/></button>
    </form>
  );
}
