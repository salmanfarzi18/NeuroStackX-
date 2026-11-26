'use client';

import { useState, type FormEvent } from 'react';
import { Activity, Barcode, Check, Cpu, GitBranch, Package, ShoppingCart, Truck } from 'lucide-react';
import { useWarehouseOS } from './provider';

const steps = [
  {label:'Goods received',icon:Truck},
  {label:'Receiving checks',icon:Barcode},
  {label:'Inventory reconciled',icon:Check},
  {label:'Stock slotted',icon:Package},
  {label:'Order received',icon:ShoppingCart},
  {label:'Pick and pack',icon:Cpu},
  {label:'Dispatch and label',icon:Truck},
  {label:'Learning feedback',icon:Activity},
];

export default function Workflow() {
  const {snapshot,busy,canOperate,command} = useWarehouseOS();
  const [cycleId, setCycleId] = useState('');
  const [sku,setSku] = useState('');
  const [units,setUnits] = useState('8');
  const [barcode,setBarcode] = useState('');
  const [expiry,setExpiry] = useState('');
  const [damaged,setDamaged] = useState(false);
  const active = snapshot?.pipeline_state.find(item => item.id === cycleId) ?? snapshot?.pipeline_state[0];
  const currentProduct = snapshot?.catalog.find(item=>item.sku===sku);

  async function receive(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const ok = await command('/workflow/trigger', {sku,units:Number(units),barcode,expiry,damaged});
    if (ok) setCycleId('');
  }

  if (!snapshot) return <p className="nsx-empty" role="status">Waiting for the workflow.</p>;
  return <>
    <section className="nsx-panel">
      <div className="nsx-panel-head">
        <div><h2>Receiving to dispatch</h2><p className="nsx-muted">{active ? active.sku + ' · ' + active.status : 'Start an order cycle to see each stage.'}</p></div>
        {active && <label className="nsx-muted">
          Receipt to inspect
          <select className="nsx-select mt-1" value={active.id} onChange={event=>setCycleId(event.target.value)}>
            {snapshot.pipeline_state.map(item=><option key={item.id} value={item.id}>{item.id} · {item.sku}</option>)}
          </select>
        </label>}
      </div>
      <div className="nsx-panel-body">
        <ol className="nsx-pipeline">
          {steps.map((step,index)=>{
            const event = active?.events.find(item=>item.step===index);
            return <li className="nsx-step" key={step.label} data-active={!!event} aria-current={active?.stage===index?'step':undefined}>
              <span className="nsx-inline text-xs text-cyan-300"><step.icon size={14} aria-hidden="true" /> {index+1}</span>
              <h3 className="mt-2">{step.label}</h3>
              <p className="nsx-muted">{event?.text ?? 'Awaiting prior step'}</p>
            </li>;
          })}
        </ol>
      </div>
    </section>
    <div className="nsx-two">
      <section className="nsx-panel">
        <div className="nsx-panel-head"><div><h2>Receive a batch</h2><p className="nsx-muted">Match the label to a catalogue SKU. A failed check puts the lot on hold.</p></div></div>
        <div className="nsx-panel-body">
          <form className="nsx-form" onSubmit={receive}>
            <label>Product
              <select value={sku} required onChange={event=>{setSku(event.target.value);setBarcode('');}}>
                <option value="">Choose a SKU</option>
                {snapshot.catalog.map(item=><option value={item.sku} key={item.sku}>{item.name} · {item.sku}</option>)}
              </select>
            </label>
            <div className="nsx-two">
              <label>Quantity<input required type="number" value={units} min={1} max={250} onChange={event=>setUnits(event.target.value)} /></label>
              <label>Expiry date<input required type="date" value={expiry} onChange={event=>setExpiry(event.target.value)} /></label>
            </div>
            <label>Scanned barcode<input required maxLength={100} value={barcode} onChange={event=>setBarcode(event.target.value)} /></label>
            {currentProduct && <p className="nsx-muted">Expected barcode {currentProduct.barcode}</p>}
            <label className="!flex items-center"><input type="checkbox" checked={damaged} onChange={event=>setDamaged(event.target.checked)} /> Damage observed</label>
            <button type="submit" className="nsx-button nsx-primary" disabled={!canOperate || !!busy || !sku}>Process receipt</button>
          </form>
        </div>
      </section>
      <div className="nsx-stack">
        <section className="nsx-panel">
          <div className="nsx-panel-head"><div><h2>Continuous learning</h2><p className="nsx-muted">Each completed dispatch updates the simulator’s ETA estimate.</p></div><GitBranch size={19} className="text-cyan-300" aria-hidden="true" /></div>
          <div className="nsx-panel-body">
            {[
              ['Collect data',snapshot.learning_loop.samples + ' observed dispatches'],
              ['Train estimate',snapshot.learning_loop.estimate == null?'Awaiting dispatch':snapshot.learning_loop.estimate + 's rolling ETA'],
              ['Evaluate performance',snapshot.learning_loop.mae == null?'Awaiting a second outcome':snapshot.learning_loop.mae + 's moving absolute error'],
              ['Apply updated ETA',snapshot.learning_loop.last_outcome ?? 'Awaiting SLA result'],
            ].map(([label,value])=><div className="nsx-metric-row" key={label}><span>{label}</span><strong>{value}</strong></div>)}
          </div>
        </section>
        <section className="nsx-panel">
          <div className="nsx-panel-head"><div><h2>Replenishment drafts</h2><p className="nsx-muted">{snapshot.purchase_drafts.length} SKU recommendations</p></div></div>
          <div className="nsx-panel-body">
            {snapshot.purchase_drafts.length === 0 && <p className="nsx-empty">No SKU is below its reorder point.</p>}
            <ul className="nsx-feed">{snapshot.purchase_drafts.map(draft => <li key={draft.sku}><b>{draft.sku} · {draft.units} units</b><p>{draft.supplier ?? 'Supplier unassigned'}</p></li>)}</ul>
          </div>
        </section>
      </div>
    </div>
    <section className="nsx-panel">
      <div className="nsx-panel-head"><div><h2>Fulfillment queue</h2><p className="nsx-muted">Latest simulated orders and test labels</p></div></div>
      <div className="nsx-panel-body nsx-table-wrap">
        {snapshot.orders.length === 0 ? <p className="nsx-empty">No orders have entered the simulator.</p> : <table className="nsx-table">
          <thead><tr>{['Order','SKU','Units','Priority','Status','AGV','Test label'].map(label=><th scope="col" key={label}>{label}</th>)}</tr></thead>
          <tbody>{snapshot.orders.map(order=><tr key={order.id}>
            <td>{order.id}</td><td>{order.sku}</td><td>{order.units}</td><td>{order.priority}</td><td>{order.status}</td><td>{order.vehicle ?? '—'}</td><td>{order.label ?? '—'}</td>
          </tr>)}</tbody>
        </table>}
      </div>
    </section>
  </>;
}
