'use client';

import { Component, useState, type ReactNode } from 'react';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { Activity, Move, Grid3X3, Layers, Radio, Route, X } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useWarehouseOS } from './provider';
import type { Overlay, WarehouseSnapshot } from './types';
import type { MapProps, MapSelection } from './warehouse-map';

const Twin3D = dynamic(() => import('./warehouse-map'), {ssr:false, loading: () => <div className="nsx-map-fallback" role="status">Loading 3D floor…</div>});
const modes = [
  { id: 'routes', name: 'Robot movement', icon: Route },
  { id: 'heat', name: 'Live heatmap', icon: Activity },
  { id: 'utilization', name: 'Utilization map', icon: Layers },
  { id: 'bottlenecks', name: 'Bottleneck Zones', icon: Grid3X3 },
] as const;

class FloorBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { blocked: boolean }> {
  state = {blocked: false};
  static getDerivedStateFromError() { return {blocked:true}; }
  render() { return this.state.blocked ? this.props.fallback : this.props.children; }
}

function FloorPlan({ snapshot, overlay, onSelect }: MapProps) {
  const {width,depth} = snapshot.warehouse;
  const position = (x: number, z: number, w = 1, d = 1) => ({
    left: 100 * x / width + '%', top: 100 * z / depth + '%', width: 100 * w / width + '%', height: 100 * d / depth + '%',
  });
  return <div className="nsx-map-fallback">
    <div className="nsx-floor" aria-label="Interactive 2D warehouse floor plan">
      {snapshot.zones_heatmap.map(zone => {
        const highlighted = overlay === 'heat' && zone.vehicles || overlay === 'utilization' && zone.utilization > 80 || overlay === 'bottlenecks' && zone.blocked;
        return <div key={zone.id} className="nsx-floor-zone" style={{...position(zone.x,zone.z,zone.w,zone.d), background:highlighted ? '#9a513e99' : zone.colour + '32'}}>
          {zone.name}{overlay === 'utilization' ? ' · ' + zone.utilization + '%' : ''}
        </div>;
      })}
      {overlay === 'routes' && snapshot.agv_fleet.flatMap(vehicle => vehicle.route.slice(1).map(([x,z],index) =>
        <span key={vehicle.id + index} aria-hidden="true" style={{...position(x+.25,z+.25,.5,.5), position:'absolute', background:'#67e8f971', borderRadius:'35%'}} />,
      ))}
      {snapshot.racks.map(rack => <button type="button" key={rack.id} aria-label={'Inspect rack ' + rack.id} className="nsx-floor-rack"
        style={position(rack.x+.15,rack.z+.14,.7,.72)} onClick={() => onSelect({kind:'rack',id:rack.id})} />)}
      {snapshot.agv_fleet.map(vehicle => <button type="button" key={vehicle.id} aria-label={'Inspect ' + vehicle.id} className="nsx-floor-agv"
        style={position(vehicle.x,vehicle.z)} onClick={() => onSelect({kind:'vehicle',id:vehicle.id})}>{vehicle.id.slice(-2)}</button>)}
    </div>
  </div>;
}

function FleetInspector({ data, selected, onClear }: {data: WarehouseSnapshot; selected: MapSelection; onClear: () => void}) {
  const vehicle = selected.kind === 'vehicle' ? data.agv_fleet.find(item => item.id === selected.id) : null;
  const rack = selected.kind === 'rack' ? data.racks.find(item => item.id === selected.id) : null;
  return <section className="nsx-panel" aria-label="Floor inspector">
    <div className="nsx-panel-head">
      <h2>{vehicle ? vehicle.id : 'Rack ' + selected.id}</h2><button className="nsx-button" type="button" onClick={onClear} aria-label="Close inspector"><X size={14} /></button>
    </div>
    <div className="nsx-panel-body nsx-stack">
      {vehicle && <>
        <p className="nsx-metric-row"><span>Status</span><strong>{vehicle.status.replaceAll('_',' ')}</strong></p>
        <p className="nsx-metric-row"><span>Battery</span><strong>{vehicle.battery}%</strong></p>
        <p className="nsx-metric-row"><span>Payload</span><strong>{vehicle.payload} units</strong></p>
        <p className="nsx-metric-row"><span>Position</span><strong>({vehicle.x}, {vehicle.z})</strong></p>
        <p className="nsx-metric-row"><span>Order</span><strong>{vehicle.order ?? 'Unassigned'}</strong></p>
      </>}
      {rack && <>
        <p className="nsx-muted">{rack.units} units in {rack.zone} storage</p>
        {data.catalog.filter(product=>product.bin===rack.id).map(product => <div className="nsx-metric-row" key={product.sku}>
          <span>{product.name}<br /><small className="nsx-muted">{product.sku}</small></span><strong>{product.available} available</strong>
        </div>)}
      </>}
    </div>
  </section>;
}

function Decisions({ data }: {data: WarehouseSnapshot}) {
  return <section className="nsx-panel">
    <div className="nsx-panel-head"><div><h2>Executive Brain</h2><p className="nsx-muted">Decision and exception feed</p></div><Radio size={17} className="text-cyan-300" aria-hidden="true" /></div>
    <div className="nsx-panel-body">
      {data.decisions.length === 0 ? <p className="nsx-empty">Start an order cycle to see decisions here.</p> : (
        <ol className="nsx-feed">
          {data.decisions.slice(0,14).map((item,index) => <li key={item.tick + '-' + index} data-severity={item.severity}>
            <span className="nsx-muted">{item.agent} · Tick {item.tick}</span><p>{item.text}</p>
          </li>)}
        </ol>
      )}
    </div>
  </section>;
}

function Throughput({ data }: {data: WarehouseSnapshot}) {
  return <section className="nsx-panel">
    <div className="nsx-panel-head"><div><h2>Order throughput</h2><p className="nsx-muted">Cumulative dispatches and picks today</p></div></div>
    <div className="nsx-panel-body nsx-chart">
      {data.throughput.length < 2 ? <p className="nsx-empty">Waiting for the first workflow run.</p> : (
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data.throughput}>
            <CartesianGrid stroke="#253653" strokeDasharray="3 4" />
            <XAxis dataKey="tick" stroke="#9db6d6" tick={{fontSize:11}} /><YAxis allowDecimals={false} stroke="#9db6d6" width={34} tick={{fontSize:11}} />
            <Tooltip labelFormatter={tick => 'Tick ' + tick} contentStyle={{background:'#101f39',border:'1px solid #425b80'}} />
            <Area name="Orders dispatched" type="monotone" dataKey="dispatched" stroke="#6b9aff" fill="#2563eb45" isAnimationActive={false} />
            <Area name="Units picked" type="monotone" dataKey="units" stroke="#63e8ef" fill="#29b6ce2c" isAnimationActive={false} />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  </section>;
}

export default function CommandCenter() {
  const {snapshot} = useWarehouseOS();
  const [overlay,setOverlay] = useState<Overlay>('routes');
  const [is3d,set3d] = useState(true);
  const [selected,setSelected] = useState<MapSelection|null>(null);
  if (!snapshot) return <p className="nsx-empty" role="status">Waiting for a warehouse snapshot.</p>;
  const props: MapProps = {snapshot,overlay,onSelect:setSelected,selected};
  const {available,unavailable} = snapshot.inventory_health;
  const availablePercent = available + unavailable ? Math.round(available / (available + unavailable) * 100) : 0;
  return <>
    <div className="nsx-split">
      <section className="nsx-panel">
        <div className="nsx-panel-head">
          <div><h2>Warehouse digital twin</h2><p className="nsx-muted">Inspect a rack or AGV on the simulated floor.</p></div>
          <button type="button" className="nsx-button" aria-pressed={!is3d} onClick={() => set3d(!is3d)}><Move size={13} /> {is3d ? 'Show 2D floor' : 'Show 3D floor'}</button>
        </div>
        <div className="nsx-toolbar" role="group" aria-label="Floor overlays">
          {modes.map(mode => <button type="button" key={mode.id} className="nsx-button" aria-pressed={overlay===mode.id} onClick={() => setOverlay(mode.id)}>
            <mode.icon size={14} aria-hidden="true" /> {mode.name}
          </button>)}
        </div>
        <div className="nsx-map">
          {is3d ? <FloorBoundary fallback={<FloorPlan {...props} />}><Twin3D {...props} /></FloorBoundary> : <FloorPlan {...props} />}
        </div>
        <div className="nsx-legend">
          {snapshot.zones_heatmap.map(zone => <span key={zone.id}><i style={{background:zone.colour}} aria-hidden="true" />{zone.name}</span>)}
        </div>
        <div className="nsx-toolbar" role="group" aria-label="Inspect simulated AGVs">
          {snapshot.agv_fleet.map(item => <button className="nsx-button" type="button" key={item.id}
            aria-pressed={selected?.kind === 'vehicle' && selected.id === item.id} onClick={() => setSelected({kind:'vehicle',id:item.id})}>{item.id} · {Math.round(item.battery)}%</button>)}
        </div>
      </section>
      <div className="nsx-stack">
        {selected && <FleetInspector data={snapshot} selected={selected} onClear={() => setSelected(null)} />}
        <Decisions data={snapshot} />
        <section className="nsx-panel">
          <div className="nsx-panel-head"><div><h2>Inventory health</h2><p className="nsx-muted">{snapshot.catalog.length} stock keeping units</p></div></div>
          <div className="nsx-panel-body">
            <div role="img" aria-label={availablePercent + '% of counted inventory is available'} className="mb-3 h-2 rounded-full bg-amber-300/65">
              <div className="h-full rounded-full bg-cyan-300" style={{width:availablePercent+'%'}} />
            </div>
            <p className="nsx-health-row"><span><i style={{background:'#67e8f9'}} />Available for picking</span><strong>{available.toLocaleString('en-IN')}</strong></p>
            <p className="nsx-health-row"><span><i style={{background:'#edc277'}} />Reserved, held or expired</span><strong>{unavailable.toLocaleString('en-IN')}</strong></p>
            <Link href="/workflow" className="mt-2 inline-flex text-sm text-cyan-300 hover:underline">View fulfillment queue</Link>
          </div>
        </section>
      </div>
    </div>
    <Throughput data={snapshot} />
  </>;
}
