import type { Metadata } from 'next';
import { PageHero, SiteFrame } from '../../../components/marketing/site-chrome';
import { RecoveryForm } from '../../../components/marketing/recovery-form';

export const metadata: Metadata = { title: 'Forgot password', robots: { index: false, follow: false } };

export default function ForgotPasswordPage() {
  return (
    <SiteFrame>
      <PageHero>
        <h1>Reset your password.</h1><p>Enter the email address provided to your workspace administrator.</p>
      </PageHero>
      <section className="ns-section"><div className="ns-container"><RecoveryForm mode="request" /></div></section>
    </SiteFrame>
  );
}
