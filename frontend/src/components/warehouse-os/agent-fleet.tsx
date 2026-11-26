'use client';

import { useRef, useState, type FormEvent } from 'react';
import { Activity, Brain, ShieldCheck, SlidersHorizontal, X } from 'lucide-react';
import { useWarehouseOS } from './provider';

export default function AgentFleet() {
  const {snapshot,canOperate,busy,command} = useWarehouseOS();
  const [selected,setSelected] = useState<string|null>(null);
  const [value,setValue] = useState('');
  const [saved,setSaved] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const current = snapshot?.agents.find(agent=>agent.id===selected);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!current) return;
    const applied = await command('/warehouse-os/agents/' + current.id + '/policy', {threshold:Number(value)}, 'PUT');
    if (applied) setSaved(true);
  }

  if (!snapshot) return <p className="nsx-empty" role="status">Waiting for the agent fleet.</p>;
  return <section>
    <div className="nsx-panel-head">
      <div><h2>M4 agent fleet</h2><p className="nsx-muted">{snapshot.agents.length} agents · Pass rates reflect checks run today.</p></div>
      <ShieldCheck size={21} className="text-cyan-300" aria-hidden="true" />
    </div>
    <div className="nsx-grid nsx-agent-grid">
      {snapshot.agents.map(agent => (
        <button type="button" className="nsx-panel nsx-agent" key={agent.id}
          onClick={() => { setSelected(agent.id); setValue(String(agent.threshold)); setSaved(false); dialog.current?.showModal(); }}>
          <span className="nsx-agent-top"><Brain size={17} className="text-cyan-300" aria-hidden="true" /><span className="nsx-agent-state" data-state={agent.status}>{agent.status}</span></span>
          <h3>{agent.name}</h3>
          <p className="nsx-muted">{agent.last_action || 'Waiting for the first check.'}</p>
          <span className="nsx-agent-top"><span className="nsx-muted">{agent.runs} checks</span><strong>{agent.confidence == null ? '—' : agent.confidence + '% passed'}</strong></span>
        </button>
      ))}
    </div>
    <dialog ref={dialog} className="nsx-drawer" aria-labelledby="agent-policy-title">
      <div className="nsx-align mb-5">
        <span className="nsx-inline text-cyan-300"><SlidersHorizontal size={17} /> Agent policy</span>
        <button className="nsx-button" type="button" aria-label="Close policy" onClick={() => dialog.current?.close()}><X size={17} /></button>
      </div>
      {current && <div className="nsx-stack">
        <h2 id="agent-policy-title">{current.name}</h2>
        <p className="nsx-muted">{current.last_action || 'Waiting for the first check.'}</p>
        <div className="nsx-metric-row"><span>Checks today</span><strong>{current.runs}</strong></div>
        <div className="nsx-metric-row"><span>Pass rate</span><strong>{current.confidence == null ? '—' : current.confidence + '%'}</strong></div>
        <form className="nsx-form" onSubmit={save}>
          <label>{current.policy} ({current.unit})
            <input type="number" required min={current.min} max={current.max} value={value}
              disabled={!canOperate} onChange={event=>{setValue(event.target.value);setSaved(false);}} />
          </label>
          <button type="submit" className="nsx-button nsx-primary" disabled={!canOperate || !!busy || Number(value) === current.threshold}>Save policy</button>
          {saved && <p role="status" className="nsx-inline text-sm text-cyan-300"><Activity size={14} /> Policy saved to the simulator.</p>}
        </form>
      </div>}
    </dialog>
  </section>;
}
