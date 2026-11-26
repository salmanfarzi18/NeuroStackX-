import Link from 'next/link';
import { PageHero, SiteFrame } from '../components/marketing/site-chrome';

export default function NotFound() {
  return (
    <SiteFrame>
      <PageHero>
        <p className="ns-kicker"><span /> Page not found</p>
        <h1>This page moved or no longer exists.</h1>
        <Link className="ns-text-link" href="/">Return to NeuroStack</Link>
      </PageHero>
    </SiteFrame>
  );
}
