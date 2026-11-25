'use client';

import { useId, useState } from 'react';
import { Activity, ArrowRight, Boxes, CircleCheck, ScanLine, Sparkles, TrendingUp, TriangleAlert } from 'lucide-react';

const stages = [
  { name: 'Observe', icon: ScanLine, title: 'See what is changing.', description: 'Bring camera observations and inventory events into a shared operational view. Detections retain their confidence so an uncertain observation can be reviewed.', input: 'Warehouse observations', output: 'Reviewable signals' },
  { name: 'Understand', icon: Boxes, title: 'Give each signal context.', description: 'Connect observations with products, stock movements, and batch records so teams can trace what has changed.', input: 'Signals and stock records', output: 'Inventory context' },
  { name: 'Predict', icon: TrendingUp, title: 'See where pressure is building.', description: 'Compare expected demand with available stock. Show the historical inputs and call out gaps before presenting a forecast.', input: 'Sales history and stock', output: 'Demand outlook' },
  { name: 'Decide', icon: Sparkles, title: 'Turn a signal into a decision.', description: 'Bring stock, expiry, and demand evidence together so warehouse managers can evaluate the recommended next step.', input: 'Forecasts and risk signals', output: 'Reviewable recommendation' },
  { name: 'Act', icon: CircleCheck, title: 'Put a person in control.', description: 'Keep an operational recommendation separate from its approval. Give the deciding team the evidence and context to act.', input: 'Reviewed recommendation', output: 'Approved action' },
  { name: 'Learn', icon: Activity, title: 'Review what happened next.', description: 'Compare the outcome with the original observation and decision. Use the record to improve the next warehouse review.', input: 'Action and outcome', output: 'Recorded feedback' },
];

const zones = [
  { name: 'Receiving', code: 'A01', status: 'Normal', detail: 'Incoming goods are checked against product records before they are placed into storage.', tone: 'normal' },
  { name: 'Cold storage', code: 'B02', status: 'Review', detail: 'An example temperature alert is waiting for review before an operator changes storage conditions.', tone: 'warning' },
  { name: 'Pick and pack', code: 'C03', status: 'Normal', detail: 'The pick zone links stock locations with items prepared for fulfilment.', tone: 'normal' },
  { name: 'Dispatch', code: 'D04', status: 'Low stock', detail: 'An example stock warning shows where demand planning and inventory counts can inform replenishment.', tone: 'warning' },
];

export function Lifecycle() {
  const [selected, setSelected] = useState(0);
  const panel = useId();
  const stage = stages[selected];
  return (
    <div className="ns-lifecycle">
      <div className="ns-stages" aria-label="Intelligence lifecycle">
        {stages.map(({ name, icon: Icon }, index) => (
          <button key={name} type="button" aria-pressed={selected === index} aria-controls={panel} onClick={() => setSelected(index)}>
            <Icon size={20} aria-hidden="true" /><span>{name}</span>
          </button>
        ))}
      </div>
      <div className="ns-stage-result" id={panel} aria-live="polite">
        <div key={stage.name} className="ns-stage-copy">
          <h3>{stage.title}</h3><p>{stage.description}</p>
        </div>
        <div className="ns-stage-diagram">
          <span>{stage.input}</span><ArrowRight size={17} aria-hidden="true" /><span>{stage.output}</span>
        </div>
      </div>
    </div>
  );
}

export function WarehousePreview() {
  const [active, setActive] = useState(0);
  const detail = useId();
  const zone = zones[active];
  return (
    <div className="ns-warehouse">
      <div className="ns-warehouse-plan">
        <div className="ns-plan-header"><span>Warehouse floor</span><span>Illustrative preview</span></div>
        <div className="ns-floor-grid" aria-label="Select a warehouse zone">
          {zones.map((entry, index) => (
            <button className="ns-zone" key={entry.code} type="button" aria-pressed={active === index} aria-controls={detail} onClick={() => setActive(index)}>
              <span className="ns-zone-code">{entry.code}</span>
              <span className="ns-rack-layout" aria-hidden="true"><i /><i /><i /><i /><i /><i /></span>
              <span>{entry.name}</span>
            </button>
          ))}
        </div>
      </div>
      <div className="ns-warehouse-detail" id={detail} aria-live="polite">
        <p className="ns-kicker">Zone {zone.code}</p>
        <h3>{zone.name}</h3>
        <p>{zone.detail}</p>
        <p className={`ns-zone-status ns-zone-${zone.tone}`}>
          {zone.tone === 'warning' ? <TriangleAlert size={16} /> : <CircleCheck size={16} />}{zone.status}
        </p>
      </div>
    </div>
  );
}
