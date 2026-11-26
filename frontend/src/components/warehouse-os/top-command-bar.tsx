'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Activity, BarChart3, BatteryCharging, Boxes, Brain, ChartNoAxesCombined, CircleDollarSign, Cpu, GitBranch, Network, Play, ShoppingBag, Snowflake, Truck, X, Zap } from 'lucide-react';
import { useWarehouseOS } from './provider';

const routes = [
  {href: '/command-center', label: 'Command Center', icon: Cpu},
  {href: '/agents', label: 'Agent Fleet', icon: Network},
  {href: '/intelligence', label: 'Intelligence', icon: Brain},
  {href: '/workflow', label: 'Workflow', icon: GitBranch},
  {href: '/benchmark', label: 'Benchmark', icon: BarChart3},
];
const money = new Intl.NumberFormat('en-IN', {style: 'currency', currency: 'INR', maximumFractionDigits: 2});
const number = new Intl.NumberFormat('en-IN', {maximumFractionDigits: 1});
const scenarios = [
  { label: 'Flash surge', endpoint: '/simulate/flash_surge', icon: Zap },
  { label: 'Cold chain spike', endpoint: '/simulate/temp_spike', icon: Snowflake },
  { label: 'AGV fault', endpoint: '/simulate/agv_fault', icon: BatteryCharging },
];

export function TopCommandBar() {
  const { snapshot, connection, canOperate, command, error, clearError, busy } = useWarehouseOS();
  const path = usePathname();
  const metrics = snapshot?.kpis;
  const kpis = [
    {label:'Orders today', value:metrics ? number.format(metrics.orders) : '—', icon: ShoppingBag},
    {label:'Units picked', value:metrics ? number.format(metrics.units) : '—', icon: Boxes},
    {label:'OTIF', value:metrics?.otif == null ? '—' : number.format(metrics.otif) + '%', icon: Truck},
    {label:'Utilization', value:metrics ? number.format(metrics.utilization) + '%' : '—', icon: ChartNoAxesCombined},
    {label:'Active AGVs', value:metrics ? number.format(metrics.active_agvs) + ' / 6' : '—', icon: Activity},
    {label:'Modeled savings', value:metrics ? money.format(metrics.cost_saved) : '—', icon: CircleDollarSign},
  ];
  const disabled = !snapshot || !canOperate || !!busy || connection === 'offline';
  const connectionLabel = { connecting: 'Connecting', live: 'Live telemetry', polling: 'HTTP updates', offline: 'Disconnected' }[connection];
  return (
    <>
      <header className="nsx-header">
        <div className="nsx-heading">
          <div className="nsx-brand">
            <div className="nsx-brand-mark"><Brain size={25} aria-hidden="true" /></div>
            <div><h1>NeuroStackX <span>OS</span></h1><p>Intelligence. Connected.</p></div>
          </div>
          <div className="nsx-heading-status">
            <span className="nsx-pill nsx-simulation">Simulation workspace</span>
            <span role="status" className="nsx-pill" data-connection={connection}><i aria-hidden="true" />{connectionLabel}</span>
          </div>
        </div>
        <nav aria-label="Warehouse OS views" className="nsx-nav">
          {routes.map(item => (
            <Link key={item.href} href={item.href} aria-current={path === item.href ? 'page' : undefined}>
              <item.icon size={15} aria-hidden="true" />{item.label}
            </Link>
          ))}
        </nav>
      </header>
      <section aria-label="Autonomous Action Layer" className="nsx-actions">
        <div className="nsx-action-label">
          <h2>Autonomous Action Layer</h2>
          <span className="nsx-muted">{snapshot?.manual_run ? 'Scenario running' : 'Operations simulator'}</span>
        </div>
        <div className="nsx-action-buttons">
          <button type="button" className="nsx-button nsx-switch" role="switch" aria-checked={snapshot?.autopilot ?? false} aria-label="Auto-Pilot"
            disabled={disabled} onClick={() => void command('/autopilot/toggle', {enabled: !snapshot?.autopilot})}>
            <i aria-hidden="true" /> Auto-Pilot <strong>{snapshot?.autopilot ? 'ON' : 'PAUSED'}</strong>
          </button>
          {scenarios.map(item => (
            <button type="button" key={item.endpoint} className="nsx-button" disabled={disabled} onClick={() => void command(item.endpoint)}>
              <item.icon size={15} aria-hidden="true" /> {item.label}
            </button>
          ))}
          <button type="button" className="nsx-button nsx-primary" disabled={disabled} onClick={() => void command('/workflow/trigger')}>
            <Play size={15} aria-hidden="true" /> {busy === '/workflow/trigger' ? 'Starting…' : 'Trigger order cycle'}
          </button>
        </div>
      </section>
      {error && <div className="nsx-alert" role="alert"><span>{error}</span><button type="button" aria-label="Dismiss error" onClick={clearError}><X size={16} /></button></div>}
      <dl aria-label="Operations metrics" className="nsx-kpis">
        {kpis.map(tile => <div key={tile.label} className="nsx-kpi">
          <dt><tile.icon size={15} aria-hidden="true" /> {tile.label}</dt><dd>{tile.value}</dd>
        </div>)}
      </dl>
    </>
  );
}
