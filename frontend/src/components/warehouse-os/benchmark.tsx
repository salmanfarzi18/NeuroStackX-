'use client';

import { useState } from 'react';
import { useWarehouseOS } from './provider';

const rupees = new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2});

export default function WarehouseBenchmark() {
  const {snapshot} = useWarehouseOS();
  const [monthlyOrders,setOrders] = useState('1000');
  const [manualSeconds,setSeconds] = useState('110');
  const [hourlyCost,setRate] = useState('180');
  const measured = snapshot?.learning_loop.estimate;
  const valid = [monthlyOrders,manualSeconds,hourlyCost].every(value=>value!==''&&Number(value)>=0);
  const difference = valid && measured!=null ? (Number(manualSeconds) - measured) * Number(monthlyOrders) / 3600 : null;
  const comparison = [
    ['Stock and expiry checks','Operator reviews inventory and labels','Receiving checks, lot holds and earliest-expiry picking'],
    ['Vehicle coordination','Operator sets picking routes','A* routing around occupied cells and racks'],
    ['Order visibility','Logs reviewed after a shift','Live simulated order states, dispatch labels and SLA outcomes'],
    ['Feedback','Compare periodic reports','Each completed dispatch updates the rolling ETA'],
  ];
  return <>
    <section className="nsx-panel">
      <div className="nsx-panel-head"><div><h2>Operations benchmark</h2><p className="nsx-muted">Compare a manual workflow with the scenarios available in NeuroStackX OS.</p></div></div>
      <div className="nsx-panel-body nsx-table-wrap">
        <table className="nsx-table"><thead><tr><th scope="col">Workflow</th><th scope="col">Manual baseline</th><th scope="col">NeuroStackX simulation</th></tr></thead>
          <tbody>{comparison.map(([area,manual,os])=><tr key={area}><th scope="row">{area}</th><td>{manual}</td><td>{os}</td></tr>)}</tbody>
        </table>
      </div>
    </section>
    <div className="nsx-two">
      <section className="nsx-panel">
        <div className="nsx-panel-head"><div><h2>Scenario inputs</h2><p className="nsx-muted">Enter your own numbers for the manual baseline.</p></div></div>
        <div className="nsx-panel-body nsx-form">
          <label>Monthly orders<input type="number" min="0" step="1" value={monthlyOrders} onChange={event=>setOrders(event.target.value)}/></label>
          <label>Manual seconds per order<input type="number" min="0" step=".1" value={manualSeconds} onChange={event=>setSeconds(event.target.value)}/></label>
          <label>Labour cost per hour (₹)<input type="number" min="0" step=".01" value={hourlyCost} onChange={event=>setRate(event.target.value)}/></label>
        </div>
      </section>
      <section className="nsx-panel">
        <div className="nsx-panel-head"><div><h2>Modeled monthly impact</h2><p className="nsx-muted">Uses simulated cycle time and the manual baseline above.</p></div></div>
        <div className="nsx-panel-body" aria-live="polite">
          <p className="nsx-metric-row"><span>Observed simulator cycle time</span><strong>{measured==null?'Awaiting a dispatch':measured+' seconds'}</strong></p>
          <p className="nsx-metric-row"><span>Monthly labour hours difference</span><strong>{difference==null?'—':difference.toFixed(1)+' hours'}</strong></p>
          <p className="nsx-metric-row"><span>Potential monthly labour savings</span><strong>{difference==null?'—':rupees.format(difference*Number(hourlyCost))}</strong></p>
          <p className="nsx-muted">Estimate covers labour time only. Hardware cost and measured warehouse performance are outside the calculation.</p>
        </div>
      </section>
    </div>
  </>;
}
