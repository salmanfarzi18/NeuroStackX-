import type { Metadata } from 'next';
import Image from 'next/image';
import Link from 'next/link';
import { ArrowLeft } from 'lucide-react';
import { Brand } from '../../components/marketing/site-chrome';
import { SignInForm } from '../../components/marketing/sign-in-form';
import { NeuralCore } from '../../components/ui/neural-core';

export const metadata: Metadata = { title: 'Sign in', robots: { index: false, follow: false } };

export default function LoginPage() {
  return (
    <main className="ns-access">
      <div className="ns-access-art">
        <Image className="ns-access-photo" src="/warehouse-aisle.webp" sizes="(max-width: 790px) 100vw, 50vw" alt="" fill />
        <div className="ns-hero-grid" aria-hidden="true" />
        <div className="ns-access-core"><NeuralCore /></div>
        <Brand />
        <div className="ns-access-copy ns-enter"><p className="ns-kicker"><span /> NeuroStack workspace</p><h1>Intelligence.<br />Connected.</h1><p>Review observations, stock, and operational decisions in your warehouse workspace.</p></div>
      </div>
      <div className="ns-access-panel">
        <div className="ns-access-body ns-enter">
          <Link className="ns-text-link" href="/"><ArrowLeft size={16} /> Back to NeuroStack</Link>
          <h2>Welcome back.</h2>
          <p>Use the account provided by your workspace administrator.</p>
          <SignInForm />
          <Link href="/forgot-password" className="ns-text-link">Forgot your password?</Link>
        </div>
      </div>
    </main>
  );
}
