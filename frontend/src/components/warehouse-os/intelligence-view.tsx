'use client';

import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { fetchAPI } from '@/lib/api';
import { useWarehouseOS } from './provider';
import type { DemandResult, VisionResult } from './types';

function Panel({title, note, children}: {title:string; note?:string; children:ReactNode}) {
  return <section className="nsx-panel">
    <div className="nsx-panel-head"><div><h2>{title}</h2>{note && <p className="nsx-muted">{note}</p>}</div></div>
    <div className="nsx-panel-body nsx-stack">{children}</div>
  </section>;
}

export default function IntelligenceView() {
  const {snapshot,canOperate,busy,command} = useWarehouseOS();
  const [sku,setSKU] = useState('');
  const [forecast,setForecast] = useState<DemandResult|null>(null);
  const [reading,setReading] = useState({temperature:'',vibration:'',picking_seconds:''});
  const [demandBusy,setDemandBusy] = useState(false);
  const [demandError,setDemandError] = useState('');
  const [image,setImage] = useState<File|null>(null);
  const [preview,setPreview] = useState('');
  const [analysis,setAnalysis] = useState<VisionResult|null>(null);
  const [visionBusy,setVisionBusy] = useState(false);
  const [visionError,setVisionError] = useState('');
  const activeSKU = sku || snapshot?.catalog[0]?.sku || '';
  const [vehicleId,setVehicleId] = useState('AGV-01');
  const vehicle = snapshot?.agv_fleet.find(item=>item.id===vehicleId);
  const metrics = snapshot?.intelligence_metrics;

  useEffect(()=>{
    if (preview) return ()=>URL.revokeObjectURL(preview);
  },[preview]);

  async function calculate(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeSKU || demandBusy) return;
    setDemandError('');
    setDemandBusy(true);
    try {
      setForecast(await fetchAPI('/warehouse-os/intelligence/' + encodeURIComponent(activeSKU), {signal:AbortSignal.timeout(30000)}));
    } catch(error) {
      setDemandError(error instanceof Error ? error.message : 'The forecast was unavailable.');
    } finally {setDemandBusy(false);}
  }

  async function inspect(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!image || visionBusy) return;
    setVisionError('');
    setVisionBusy(true);
    try {
      const payload = new FormData();
      payload.set('image',image);
      setAnalysis(await fetchAPI('/warehouse-os/vision',{method:'POST',body:payload,signal:AbortSignal.timeout(60000)}));
    } catch(error) {
      setVisionError(error instanceof Error ? error.message : 'The photo could not be analyzed.');
    } finally {setVisionBusy(false);}
  }

  return <div className="nsx-two">
    <Panel title="YOLO receiving vision" note="Upload a receiving photo to run object detection and label OCR.">
      <form className="nsx-form" onSubmit={inspect}>
        <label>Receiving photo<input type="file" accept="image/jpeg,image/png,image/webp" disabled={!canOperate || visionBusy} onChange={event=>{
          const selected = event.target.files?.[0] ?? null;
          setImage(selected);
          setPreview(selected ? URL.createObjectURL(selected) : '');
          setAnalysis(null);
          setVisionError('');
        }} /></label>
        <button type="submit" className="nsx-button nsx-primary" disabled={!canOperate || !image || visionBusy}>{visionBusy?'Analyzing photo…':'Analyze receiving photo'}</button>
      </form>
      {visionError && <p role="alert" className="nsx-alert">{visionError}</p>}
      {preview && image && <figure className="nsx-preview">
        {/* A local blob URL stays in the browser until the operator submits the photo. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={preview} alt="Uploaded receiving photo" />
        <div aria-hidden="true">{analysis?.objects.map((object,index)=>{
          const [x1,y1,x2,y2] = object.box;
          return <b key={index} style={{left:x1*100+'%',top:y1*100+'%',width:(x2-x1)*100+'%',height:(y2-y1)*100+'%'}}><span>{object.label}</span></b>;
        })}</div>
      </figure>}
      {analysis && <p role="status" className="nsx-muted">{analysis.objects.length} detection{analysis.objects.length===1?'':'s'} · Weights {analysis.weights}</p>}
      {analysis && analysis.objects.length>0 && <ul className="nsx-feed">{analysis.objects.map((item,index)=><li key={index}>{item.label} · {Math.round(item.score*100)}%</li>)}</ul>}
    </Panel>
    <Panel title="EasyOCR label scanner" note="Review detected text and possible dates before receiving a lot.">
      {analysis ? <>
        {analysis.ocr_status === 'unavailable' && <p className="nsx-empty">OCR weights are unavailable on this machine. Barcode decoding and vision results are still shown.</p>}
        <p className="nsx-metric-row"><span>Barcodes</span><strong className="wrap-anywhere">{analysis.barcodes.join(', ') || 'None decoded'}</strong></p>
        <p className="nsx-metric-row"><span>Possible label dates</span><strong>{analysis.label_dates.join(', ') || 'None recognized'}</strong></p>
        {analysis.text.length>0 && <ul className="nsx-feed">{analysis.text.map((line,index)=><li key={index}>{line.text} <span className="nsx-muted">· {Math.round(line.score*100)}%</span></li>)}</ul>}
      </> : <p className="nsx-empty">Text and barcodes from your photo appear here.</p>}
    </Panel>
    <Panel title="LSTM demand forecast" note="Trains on recorded daily sales for the selected SKU.">
      <form className="nsx-form" onSubmit={calculate}>
        <label>Forecast SKU<select value={activeSKU} disabled={demandBusy} onChange={event=>{setSKU(event.target.value);setForecast(null);setDemandError('');}}>
          {snapshot?.catalog.map(product=><option key={product.sku} value={product.sku}>{product.name}</option>)}
        </select></label>
        <button type="submit" className="nsx-button nsx-primary" disabled={!activeSKU || demandBusy}>{demandBusy?'Training and evaluating…':'Calculate forecast'}</button>
      </form>
      {demandError && <p role="alert" className="nsx-alert">{demandError}</p>}
      {forecast?.status==='insufficient_history' && <p className="nsx-empty">At least {forecast.required_days} days of sales are needed to train this model.</p>}
      {forecast?.forecast && <>
        <div className="nsx-chart">
          <ResponsiveContainer width="100%" height="100%"><LineChart data={forecast.forecast}>
            <CartesianGrid stroke="#253653" strokeDasharray="3 4" /><XAxis dataKey="day" tickFormatter={day=>day.slice(5)} stroke="#a8c0e3" tick={{fontSize:10}}/>
            <YAxis stroke="#a8c0e3" width={35} tick={{fontSize:10}}/><Tooltip contentStyle={{background:'#101f39',border:'1px solid #425b80'}}/>
            <Line name="LSTM units" dataKey="lstm" stroke="#63e8ef" strokeWidth={2.5} isAnimationActive={false}/>
            <Line name="XGBoost units" dataKey="xgboost" stroke="#8c9eff" strokeWidth={2} strokeDasharray="6 4" isAnimationActive={false}/>
          </LineChart></ResponsiveContainer>
        </div>
        <p className="nsx-muted">Cyan LSTM · Dashed blue XGBoost</p>
        <p className="nsx-metric-row"><span>LSTM holdout error</span><strong>{forecast.metrics?.lstm_mae} units/day</strong></p>
      </>}
    </Panel>
    <Panel title="XGBoost reorder predictor" note="Reorder target combines lead-time demand and forecast error.">
      {forecast?.reorder && forecast.metrics ? <>
        <p className="nsx-metric-row"><span>Sellable stock at calculation</span><strong>{forecast.available} units</strong></p>
        <p className="nsx-metric-row"><span>{forecast.reorder.lead_days}-day reorder target</span><strong>{forecast.reorder.target} units</strong></p>
        <p className="nsx-metric-row"><span>Shortfall</span><strong>{forecast.reorder.shortfall} units</strong></p>
        <p className="nsx-metric-row"><span>XGBoost holdout error</span><strong>{forecast.metrics.xgboost_mae} units/day</strong></p>
        <p className="nsx-muted">{forecast.metrics.training_days} training days · {forecast.metrics.holdout_days}-day holdout · Last-value baseline error {forecast.metrics.baseline_mae} units/day</p>
      </> : <p className="nsx-empty">Calculate a forecast to see the reorder target.</p>}
    </Panel>
    <Panel title="Isolation Forest anomaly radar" note={metrics?.source || 'Waiting for telemetry'}>
      {metrics && <>
        <p className="nsx-metric-row"><span>Cold storage</span><strong>{metrics.temperature.toFixed(1)} °C{metrics.cooling?' · Cooling':''}</strong></p>
        <p className="nsx-metric-row"><span>Vibration index</span><strong>{metrics.vibration}</strong></p>
        <p className="nsx-metric-row"><span>Picking latency</span><strong>{metrics.pick_latency}s</strong></p>
        {metrics.anomaly && <p className="nsx-muted">{metrics.anomaly.flagged?'Outlier flagged':'Within modeled range'} · Score {metrics.anomaly.score} · {metrics.anomaly.calibration}</p>}
      </>}
      <form className="nsx-form" onSubmit={async event=>{
        event.preventDefault();
        await command('/warehouse-os/sensors',{temperature:Number(reading.temperature),vibration:Number(reading.vibration),picking_seconds:Number(reading.picking_seconds)});
      }}>
        <div className="nsx-two">
          <label>Temperature (°C)<input required type="number" step=".1" min="-30" max="65" value={reading.temperature} onChange={event=>setReading({...reading,temperature:event.target.value})}/></label>
          <label>Vibration index<input required type="number" step=".01" min="0" max="30" value={reading.vibration} onChange={event=>setReading({...reading,vibration:event.target.value})}/></label>
        </div>
        <label>Picking time (seconds)<input required type="number" step=".1" min="0" max="3600" value={reading.picking_seconds} onChange={event=>setReading({...reading,picking_seconds:event.target.value})}/></label>
        <button type="submit" className="nsx-button" disabled={!canOperate||!!busy}>Evaluate sensor reading</button>
      </form>
    </Panel>
    <Panel title="A* path optimizer" note="Limits each move to free grid cells and accounts for local congestion.">
      <label className="nsx-form nsx-muted">Vehicle
        <select value={vehicleId} onChange={event=>setVehicleId(event.target.value)}>
          {snapshot?.agv_fleet.map(item=><option key={item.id} value={item.id}>{item.id}</option>)}
        </select>
      </label>
      {vehicle && <>
        <p className="nsx-metric-row"><span>Position</span><strong>({vehicle.x}, {vehicle.z})</strong></p>
        <p className="nsx-metric-row"><span>Route wait events</span><strong>{vehicle.waits}</strong></p>
        <p className="nsx-metric-row"><span>Waypoints remaining</span><strong>{Math.max(0,vehicle.route.length-1)}</strong></p>
        <p className="nsx-muted wrap-anywhere">{vehicle.route.length ? vehicle.route.map(([x,z])=>'('+x+', '+z+')').join(' → ') : 'No route is active for this vehicle.'}</p>
      </>}
    </Panel>
  </div>;
}
