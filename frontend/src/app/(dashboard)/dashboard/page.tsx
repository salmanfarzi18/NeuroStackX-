'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowUpRight, Boxes, ChartColumn, CircleAlert, Layers, ListChecks, ScanLine, Sparkles } from 'lucide-react';
import { api } from '../../../lib/api';

type Summary = {
  total_skus: number;
  low_stock_count: number;
  ai_recommendations_count: number;
  total_sales: number;
  total_expenses: number;
  inventory_value: number;
};

type Widgets = {
  low_stock: { product_id: number; name: string; sku: string; quantity_on_hand: number; reorder_point: number }[];
  ai_recommendations: { id: number; title: string; product_name: string; description: string }[];
};

type Trends = { monthly_trend: { name: string; sales: number; expenses: number }[] };
type Result<T> = T | null | 'unavailable';

const links = [
  { href: '/warehouse-twin', label: 'Warehouse twin', icon: Layers },
  { href: '/vision-center', label: 'Vision review', icon: ScanLine },
  { href: '/forecasts', label: 'Demand forecasts', icon: ChartColumn },
  { href: '/expiry-center', label: 'Expiry risks', icon: CircleAlert },
  { href: '/executive-assistant', label: 'Ask NeuroStack', icon: Sparkles },
];

const number = new Intl.NumberFormat('en');
const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 });
const panel = 'rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] p-5';

function DataStatus({ unavailable }: { unavailable?: boolean }) {
  return <p className="text-sm text-[var(--text-secondary)]" role="status">{unavailable ? 'This data could not be loaded.' : 'Loading warehouse records…'}</p>;
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<Result<Summary>>(null);
  const [widgets, setWidgets] = useState<Result<Widgets>>(null);
  const [trends, setTrends] = useState<Result<Trends>>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    api.dashboard.getSummary().then(value => { if (active) setSummary(value); }).catch(() => { if (active) setSummary('unavailable'); });
    api.dashboard.getWidgets().then(value => { if (active) setWidgets(value); }).catch(() => { if (active) setWidgets('unavailable'); });
    api.dashboard.getCharts().then(value => { if (active) setTrends(value); }).catch(() => { if (active) setTrends('unavailable'); });
    return () => { active = false; };
  }, [version]);

  const loadedSummary = summary !== 'unavailable' ? summary : null;
  const loadedWidgets = widgets !== 'unavailable' ? widgets : null;
  const loadedTrends = trends !== 'unavailable' ? trends : null;
  const metrics = [
    { title: 'Product SKUs', value: loadedSummary?.total_skus, icon: Boxes, href: '/products' },
    { title: 'Stock records at or below threshold', value: loadedSummary?.low_stock_count, icon: CircleAlert, href: '/inventory' },
    { title: 'Recommendations awaiting review', value: loadedSummary?.ai_recommendations_count, icon: ListChecks, href: '/recommendations' },
    { title: 'Recorded inventory value', value: loadedSummary?.inventory_value, icon: ChartColumn, href: '/analytics', amount: true },
  ];

  return (
    <section className="space-y-6 pb-8">
      <header className="flex flex-wrap items-end justify-between gap-4 pb-1">
        <div>
          <h2 className="text-3xl font-semibold tracking-tight">Operational overview</h2>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            {process.env.NEXT_PUBLIC_WAREHOUSE_DEMO === 'true'
              ? 'Chennai quick-commerce demo · Sample warehouse records in INR'
              : 'Review recorded stock, movement, and decisions that need attention.'}
          </p>
        </div>
        <button type="button" className="rounded-lg border border-[var(--border-app)] bg-[var(--bg-card)] px-4 py-2 text-sm" onClick={() => setVersion(version + 1)}>Refresh data</button>
      </header>

      {!loadedSummary && <DataStatus unavailable={summary === 'unavailable'} />}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map(({ title, value, icon: Icon, href, amount }) => (
          <Link className={panel + ' group'} href={href} key={title}>
            <div className="mb-4 flex justify-between text-[var(--primary-purple)]"><Icon size={20} aria-hidden="true" /><ArrowUpRight size={15} aria-hidden="true" /></div>
            <p className="mb-1 text-sm text-[var(--text-secondary)]">{title}</p>
            <p className="text-3xl font-semibold tabular-nums">{value === undefined ? '—' : (amount ? currency : number).format(value)}</p>
          </Link>
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <section className={panel} aria-labelledby="low-stock">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2"><h3 id="low-stock" className="text-lg font-semibold">Low-stock watch</h3><Link className="text-sm underline" href="/inventory">Open inventory</Link></div>
          {!loadedWidgets ? <DataStatus unavailable={widgets === 'unavailable'} /> : loadedWidgets.low_stock.length === 0
            ? <p className="text-sm text-[var(--text-secondary)]">No recorded stock is at or below its threshold.</p>
            : <ul className="divide-y divide-[var(--border-app)]">{loadedWidgets.low_stock.map((item, index) => (
              <li key={item.sku + index} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                <div><p className="font-medium">{item.name}</p><p className="text-xs text-[var(--text-secondary)]">{item.sku}</p></div>
                <p className="self-center text-[var(--text-secondary)]">{number.format(item.quantity_on_hand)} in stock · {number.format(item.reorder_point)} threshold</p>
              </li>
            ))}</ul>}
        </section>

        <section className={panel} aria-labelledby="review-queue">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2"><h3 id="review-queue" className="text-lg font-semibold">Decision review</h3><Link className="text-sm underline" href="/recommendations">Open review queue</Link></div>
          {!loadedWidgets ? <DataStatus unavailable={widgets === 'unavailable'} /> : loadedWidgets.ai_recommendations.length === 0
            ? <p className="text-sm text-[var(--text-secondary)]">No recorded recommendations are waiting for review.</p>
            : <ul className="divide-y divide-[var(--border-app)]">{loadedWidgets.ai_recommendations.map(item => (
              <li className="py-3 text-sm" key={item.id}><p className="font-medium">{item.title}</p><p className="text-[var(--text-secondary)]">{item.product_name}</p></li>
            ))}</ul>}
        </section>
      </div>

      <section className={panel} aria-labelledby="monthly-activity">
        <div className="mb-4 flex justify-between gap-3"><h3 id="monthly-activity" className="text-lg font-semibold">Recorded sales and expenses</h3><Link className="text-sm underline" href="/analytics">Open analytics</Link></div>
        {!loadedTrends ? <DataStatus unavailable={trends === 'unavailable'} /> : <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{loadedTrends.monthly_trend.map(row => (
          <div className="space-y-2 rounded-lg border border-[var(--border-app)] p-3" key={row.name}>
            <dt className="text-sm font-semibold">{row.name}</dt><dd className="text-xs">Sales {currency.format(row.sales)}</dd><dd className="text-xs text-[var(--text-secondary)]">Expenses {currency.format(row.expenses)}</dd>
          </div>
        ))}</dl>}
      </section>

      <nav aria-label="Warehouse modules" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {links.map(({ href, label, icon: Icon }) => <Link className={panel + ' flex items-center gap-3 text-sm'} href={href} key={href}><Icon size={18} aria-hidden="true" />{label}</Link>)}
      </nav>
    </section>
  );
}
