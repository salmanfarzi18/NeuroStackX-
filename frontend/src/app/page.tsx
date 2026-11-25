import Image from 'next/image';
import Link from 'next/link';
import { ArrowDown, ArrowRight, ArrowUpRight, Boxes, ScanLine, TrendingUp, TriangleAlert } from 'lucide-react';
import { DemoCTA, SiteFrame } from '../components/marketing/site-chrome';
import { Lifecycle, WarehousePreview } from '../components/marketing/lifecycle';

const capabilities = [
  { label: 'Inventory intelligence', description: 'Trace stock levels, batch records, and movements from receiving to dispatch.', href: '/platform#inventory', icon: Boxes },
  { label: 'Computer vision', description: 'Review product detections and visual evidence in their operational context.', href: '/technology#vision', icon: ScanLine },
  { label: 'Demand forecasting', description: 'Compare historical demand with a forecast your team can use to plan stock.', href: '/solutions#demand', icon: TrendingUp },
  { label: 'Expiry and risk', description: 'Find time-sensitive stock and make decisions with the relevant evidence in view.', href: '/solutions#risk', icon: TriangleAlert },
];

export default function Home() {
  return (
    <SiteFrame>
      <section className="ns-hero" aria-labelledby="hero-heading">
        <Image fill sizes="100vw" preload src="/warehouse-aisle.webp" alt="" className="ns-hero-image" />
        <div className="ns-hero-shade" aria-hidden="true" />
        <div className="ns-hero-grid" aria-hidden="true" />
        <div className="ns-container ns-hero-inner">
          <div className="ns-hero-content">
            <p className="ns-kicker"><span /> Warehouse intelligence platform</p>
            <h1 id="hero-heading">Intelligence.<br/><em>Connected.</em></h1>
            <p className="ns-hero-description">One operational view for what your warehouse sees, what your team knows, and what needs attention next.</p>
            <div className="ns-hero-actions">
              <Link className="ns-button ns-button-primary" href="/platform">Explore the platform <ArrowUpRight size={18} /></Link>
              <a className="ns-button ns-button-outline" href="#how-it-works">See how it works <ArrowDown size={17} /></a>
            </div>
          </div>
          <div className="ns-core" aria-hidden="true"><i /><i /><i /><b /><span /></div>
          <div className="ns-hero-index"><ScanLine size={16} /><span>Warehouse digital twin</span><span>Visual concept</span></div>
        </div>
      </section>
      <div className="ns-hero-strip">
        <div className="ns-container">{capabilities.map(({ label, href, icon: Icon }) => (
          <Link key={href} href={href}><Icon size={17} /><span>{label}</span><ArrowUpRight size={14} /></Link>
        ))}</div>
      </div>
      <section id="how-it-works" className="ns-section">
        <div className="ns-container">
          <div className="ns-section-heading">
            <div><p className="ns-kicker"><span /> How it works</p><h2>From observation<br/>to action.</h2></div>
            <p>Inventory records, cameras, and demand forecasts answer different questions. NeuroStack brings their evidence together so your team can see what changed, decide what to do, and follow the result.</p>
          </div>
          <Lifecycle />
        </div>
      </section>
      <section className="ns-section ns-section-alt">
        <div className="ns-container">
          <div className="ns-section-heading">
            <div><p className="ns-kicker"><span /> Digital twin</p><h2>See where it happens.</h2></div>
            <p>Select a zone to see how a floor map can connect locations with stock, sensor signals, and issues that need attention.</p>
          </div>
          <WarehousePreview />
        </div>
      </section>
      <section className="ns-section">
        <div className="ns-container">
          <div className="ns-section-heading">
            <div><p className="ns-kicker"><span /> Platform capabilities</p><h2>Know where to look.</h2></div>
            <p>Give each operational question a clear place to start, from a low stock count to a batch approaching expiry.</p>
          </div>
          <div className="ns-capabilities">
            {capabilities.map(({ label, description, icon: Icon, href }) => (
              <Link href={href} className="ns-capability" key={label}>
                <Icon size={24} aria-hidden="true" /><h3>{label}</h3><p>{description}</p><ArrowUpRight size={20} aria-hidden="true" />
              </Link>
            ))}
          </div>
        </div>
      </section>
      <section className="ns-section ns-section-alt">
        <div className="ns-container ns-feature-row">
          <div><p className="ns-kicker"><span /> AI agents</p><h2>Specialized roles.<br/>A shared decision.</h2></div>
          <div><p>Inventory, demand, expiry, and vision each provide a different piece of evidence. See where those inputs are combined and where an operator reviews the result.</p><Link className="ns-text-link" href="/ai-agents">Explore the agent architecture <ArrowRight size={16} /></Link></div>
        </div>
      </section>
      <DemoCTA />
    </SiteFrame>
  );
}
