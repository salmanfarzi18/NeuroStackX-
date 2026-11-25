import type { Metadata } from 'next';
import { SiteFrame } from '../../../components/marketing/site-chrome';
import { RecoveryForm } from '../../../components/marketing/recovery-form';

export const metadata: Metadata = { title: 'Set a new password', robots: { index: false, follow: false }, referrer: 'no-referrer' };

export default function ResetPasswordPage() {
  return (
    <SiteFrame>
      <section className="ns-detail-hero"><div className="ns-container">
        <h1>Choose a new password.</h1><p>Use at least 12 characters.</p>
      </div></section>
      <section className="ns-section"><div className="ns-container"><RecoveryForm mode="reset" /></div></section>
    </SiteFrame>
  );
}
