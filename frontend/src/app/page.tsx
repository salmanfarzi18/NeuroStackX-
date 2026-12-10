import Link from 'next/link';
import { ArrowDown, ArrowRight, Boxes, BrainCircuit, Download, ScanLine } from 'lucide-react';
import { SiteFrame } from '../components/marketing/site-chrome';
import { WarehouseTour } from '../components/marketing/warehouse-tour';

const layers = [
  {
    title: 'Capture the event',
    description: 'Barcode lookup and label reading turn a receiving scan into a batch record with a SKU and expiry date.',
    href: '/technology#vision',
    icon: ScanLine,
  },
  {
    title: 'Update the floor',
    description: 'FastAPI connects stock records, rack locations and simulated sensor events to the digital twin.',
    href: '/platform#inventory',
    icon: Boxes,
  },
  {
    title: 'Plan the next move',
    description: 'Forecasts and warehouse rules help teams spot shortages, prioritize batches and review the next action.',
    href: '/ai-agents',
    icon: BrainCircuit,
  },
];

export default function Home() {
  return (
    <SiteFrame>
      <div className="ns-home">
        <section className="ns-home-intro" aria-labelledby="home-heading">
          <div className="ns-home-wrap">
            <p className="ns-home-product">NeuroStackX OS</p>
            <h1 id="home-heading">See the whole <br className="ns-home-break" /><em>warehouse.</em></h1>
            <p className="ns-home-lead">Explore how receiving, stock, expiry and dispatch work together in a simulated warehouse.</p>
            <div className="ns-home-actions">
              <a className="ns-button ns-home-primary" href="#warehouse-model">Explore the warehouse <ArrowDown size={17} aria-hidden="true" /></a>
              <Link className="ns-home-link" href="/login">Open workspace <ArrowRight size={17} aria-hidden="true" /></Link>
            </div>
          </div>
        </section>
        <WarehouseTour />
        <section className="ns-home-build ns-home-wrap" id="how-it-works" aria-labelledby="home-build-heading">
          <h2 id="home-build-heading">How we built it</h2>
          <ol className="ns-home-layers">
            {layers.map(({ title, description, href, icon: Icon }) => (
              <li key={title}>
                <Icon size={23} aria-hidden="true" />
                <h3>{title}</h3>
                <p>{description}</p>
                <Link href={href} aria-label={`Learn more: ${title}`}>Learn more <ArrowRight size={15} aria-hidden="true" /></Link>
              </li>
            ))}
          </ol>
          <aside className="ns-home-dataset" aria-labelledby="home-dataset-heading">
            <div>
              <h3 id="home-dataset-heading">Chennai quick-commerce demo data</h3>
              <p>Explore 36 sample products across three fictional dark stores, with stock, batch expiry, sales and forecast records.</p>
            </div>
            <a className="ns-button ns-button-outline" href="/chennai-demo-dataset.zip" download>Download sample CSVs <Download size={16} aria-hidden="true" /></a>
          </aside>
        </section>
        <section className="ns-home-close" aria-labelledby="home-close-heading">
          <div className="ns-home-wrap">
            <h2 id="home-close-heading">Explore the workspace</h2>
            <Link className="ns-button ns-home-primary" href="/request-demo">Request a demo <ArrowRight size={17} aria-hidden="true" /></Link>
          </div>
        </section>
      </div>
    </SiteFrame>
  );
}
