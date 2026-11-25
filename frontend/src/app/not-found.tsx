import Link from 'next/link';
import { SiteFrame } from '../components/marketing/site-chrome';

export default function NotFound() {
  return (
    <SiteFrame>
      <section className="ns-detail-hero">
        <div className="ns-container">
          <p className="ns-kicker"><span /> Page not found</p>
          <h1>This page moved or no longer exists.</h1>
          <Link className="ns-text-link" href="/">Return to NeuroStack</Link>
        </div>
      </section>
    </SiteFrame>
  );
}
