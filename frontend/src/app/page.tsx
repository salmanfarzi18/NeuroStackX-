import Link from 'next/link';
import { ArrowUpRight, BrainCircuit, Database, ScanLine, Workflow } from 'lucide-react';
import { DemoCTA, SiteFrame } from '../components/marketing/site-chrome';
import { WarehouseTour } from '../components/marketing/warehouse-tour';

const architecture = [
  { title: 'Capture', description: 'YOLO detects products in images. EasyOCR reads batch and expiry labels for review at receiving.', href: '/technology#vision', icon: ScanLine },
  { title: 'Connect', description: 'FastAPI connects inventory events, stock records and warehouse locations to the digital twin.', href: '/platform#inventory', icon: Database },
  { title: 'Decide', description: 'Forecasts, reorder models and specialist agents flag demand shifts, low stock and batches approaching expiry.', href: '/ai-agents', icon: BrainCircuit },
  { title: 'Execute', description: 'The simulator tests pick paths, dispatch and replenishment. The team can review those decisions in the workspace.', href: '/solutions', icon: Workflow },
];

export default function Home() {
  return (
    <SiteFrame>
      <WarehouseTour />
      <section className="ns-section ns-review-example" aria-labelledby="example-heading">
        <div className="ns-container ns-review-example-grid">
          <div className="ns-review-intro">
            <h2 id="example-heading">Which batch ships first?</h2>
            <p>When two batches contain the same product, the picking simulator uses first-expired, first-out. It prioritizes the eligible batch with the nearer expiry date.</p>
            <Link href="#tour-dispatch">See the dispatch workflow <ArrowUpRight size={16} aria-hidden="true" /></Link>
          </div>
          <figure className="ns-review-card">
            <figcaption>Example order · 6 packs of biscuits</figcaption>
            <dl>
              <div><dt>Batch A</dt><dd>8 packs · expires in 4 days</dd></div>
              <div><dt>Batch B</dt><dd>20 packs · expires in 12 days</dd></div>
            </dl>
            <p><strong>Pick 6 from Batch A</strong><span>2 packs remain in the earlier batch.</span></p>
          </figure>
        </div>
      </section>
      <section className="ns-section ns-section-alt ns-tour-architecture" aria-labelledby="architecture-heading">
        <div className="ns-container">
          <div className="ns-section-heading">
            <div><p className="ns-kicker"><span aria-hidden="true" /> How we built it</p><h2 id="architecture-heading">One connected system.</h2></div>
            <p>Receiving, stock checks, picking and dispatch can each leave their own records. NeuroStack connects those records so teams can trace what happened and decide what comes next.</p>
          </div>
          <div className="ns-capabilities">
            {architecture.map(({ title, description, href, icon: Icon }) => (
              <Link href={href} className="ns-capability" key={title}>
                <Icon size={25} aria-hidden="true" /><h3>{title}</h3><p>{description}</p><ArrowUpRight size={19} aria-hidden="true" />
              </Link>
            ))}
          </div>
        </div>
      </section>
      <DemoCTA />
    </SiteFrame>
  );
}
