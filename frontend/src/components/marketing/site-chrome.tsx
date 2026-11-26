import Image from 'next/image';
import Link from 'next/link';
import { ArrowRight, ArrowUpRight, Menu } from 'lucide-react';
import type { ReactNode } from 'react';
import { NeuralCore } from '../ui/neural-core';
import './marketing.css';

const navigation = [
  ['Platform', '/platform'], ['Solutions', '/solutions'], ['Technology', '/technology'],
  ['AI Agents', '/ai-agents'], ['About', '/about'],
];

export function Brand({ href = '/' }: { href?: string }) {
  return (
    <Link className="ns-brand" href={href} aria-label="NeuroStack home">
      <Image src="/neurostack-mark.svg" width={36} height={36} alt="" />
      <span>NeuroStack<span className="ns-brand-dot">.</span></span>
    </Link>
  );
}

export function SiteHeader() {
  return (
    <header className="ns-header">
      <div className="ns-container ns-header-inner">
        <Brand />
        <nav aria-label="Main navigation" className="ns-nav">
          {navigation.map(([label, href]) => <Link key={href} href={href}>{label}</Link>)}
        </nav>
        <div className="ns-header-actions">
          <Link className="ns-login-link" href="/login">Sign in</Link>
          <Link className="ns-button ns-button-outline ns-header-cta" href="/request-demo">Request demo <ArrowUpRight size={15} /></Link>
        </div>
        <details className="ns-mobile-nav">
          <summary aria-label="Main navigation"><Menu size={23} /></summary>
          <nav aria-label="Mobile navigation">
            {navigation.map(([label, href]) => <Link key={href} href={href}>{label}</Link>)}
            <Link href="/login">Sign in</Link>
            <Link href="/request-demo">Request demo <ArrowUpRight size={15} /></Link>
          </nav>
        </details>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="ns-footer">
      <div className="ns-container ns-footer-grid">
        <div><Brand /><p>Intelligence. Connected.</p></div>
        <nav aria-label="Footer platform links">
          <span>Platform</span>
          <Link href="/platform">Overview</Link><Link href="/solutions">Solutions</Link><Link href="/technology">Technology</Link>
          <Link href="/ai-agents">AI Agents</Link>
        </nav>
        <nav aria-label="Footer company links">
          <span>Company</span>
          <Link href="/about">About</Link><Link href="/research">Research</Link><Link href="/contact">Contact</Link>
          <Link href="/request-demo">Request demo</Link>
        </nav>
        <nav aria-label="Footer legal and access links">
          <span>Resources</span>
          <Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link><Link href="/login">Sign in <ArrowUpRight size={13} /></Link>
        </nav>
      </div>
      <div className="ns-container ns-footer-bottom"><span>© {new Date().getFullYear()} NeuroStack</span><span>Warehouse intelligence platform</span></div>
    </footer>
  );
}

export function SiteFrame({ children }: { children: ReactNode }) {
  return (
    <div className="ns-site">
      <a className="ns-skip" href="#main-content">Skip to content</a>
      <SiteHeader />
      <main id="main-content">{children}</main>
      <SiteFooter />
    </div>
  );
}

export function PageHero({ children }: { children: ReactNode }) {
  return (
    <section className="ns-detail-hero">
      <div className="ns-hero-grid" aria-hidden="true" />
      <div className="ns-container ns-detail-inner">
        <div className="ns-enter">{children}</div>
        <div className="ns-detail-core"><NeuralCore /></div>
      </div>
    </section>
  );
}

export function DemoCTA() {
  return (
    <section className="ns-cta">
      <div className="ns-container ns-cta-inner">
        <div>
          <p className="ns-kicker"><span /> See where it fits</p>
          <h2>Start with your warehouse.</h2>
          <p>Bring a real operational challenge. We’ll walk through how NeuroStack could help your team investigate it.</p>
        </div>
        <Link className="ns-button ns-button-primary" href="/request-demo">Request a demo <ArrowRight size={18} /></Link>
      </div>
    </section>
  );
}
