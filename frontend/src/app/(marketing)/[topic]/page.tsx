import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { InquiryForm } from '../../../components/marketing/inquiry-form';
import { DemoCTA, SiteFrame } from '../../../components/marketing/site-chrome';
import { isPublicPage, publicPages } from '../../../lib/public-content';

type Props = { params: Promise<{ topic: string }> };

export function generateStaticParams() {
  return Object.keys(publicPages).map(topic => ({ topic }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { topic } = await params;
  if (!isPublicPage(topic)) return {};
  const page = publicPages[topic];
  return {
    title: page.label,
    description: page.intro,
    alternates: { canonical: `/${topic}` },
    ...((topic === 'privacy' || topic === 'terms') && { robots: { index: false } }),
  };
}

export default async function TopicPage({ params }: Props) {
  const { topic } = await params;
  if (!isPublicPage(topic)) notFound();
  const page = publicPages[topic];
  const purpose = topic === 'contact' ? 'contact' : topic === 'request-demo' ? 'demo' : null;
  return (
    <SiteFrame>
      <section className="ns-detail-hero">
        <div className="ns-container">
          <p className="ns-kicker"><span /> {page.label}</p>
          <h1>{page.title}</h1><p>{page.intro}</p>
        </div>
      </section>
      <section className="ns-section">
        <div className="ns-container">
          {purpose ? <InquiryForm purpose={purpose} /> : (
            <div className="ns-detail-content">
              {page.sections.map(section => (
                <article className="ns-detail-card" id={section.id} key={section.id}>
                  <h2>{section.title}</h2><p>{section.body}</p>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>
      {!purpose && !['privacy', 'terms'].includes(topic) && <DemoCTA />}
    </SiteFrame>
  );
}
