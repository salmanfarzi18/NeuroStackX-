'use client';

import dynamic from 'next/dynamic';
import Image from 'next/image';
import Link from 'next/link';
import { ArrowDown, ArrowUpRight, Box, Pause, Play } from 'lucide-react';
import { Component, useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { chapters } from './warehouse-tour-content';
import './warehouse-tour.css';

const Scene = dynamic(()=>import('./warehouse-tour-scene'),{ssr:false});
const motionMedia = '(prefers-reduced-motion: reduce)';

function subscribeToMotion(callback:()=>void) {
  const query = window.matchMedia(motionMedia);
  query.addEventListener('change',callback);
  return ()=>query.removeEventListener('change',callback);
}

class CanvasBoundary extends Component<{children:ReactNode;onUnavailable:()=>void},{unavailable:boolean}> {
  state = {unavailable:false};
  static getDerivedStateFromError() { return {unavailable:true}; }
  componentDidCatch() { this.props.onUnavailable(); }
  render() { return this.state.unavailable ? null : this.props.children; }
}

function stepAt(anchors: number[], focus: number) {
  const next = anchors.findIndex(anchor=>anchor>focus);
  if(next===-1) return anchors.length-1;
  if(next===0) return 0;
  const start=anchors[next-1], end=anchors[next];
  return next-1+(focus-start)/Math.max(1,end-start);
}

export function WarehouseTour() {
  const [chapter,setChapter] = useState(0);
  const [ready,setReady] = useState(false);
  const [paused,setPaused] = useState(false);
  const [nearStage,setNearStage] = useState(false);
  const reduced = useSyncExternalStore(subscribeToMotion,()=>window.matchMedia(motionMedia).matches,()=>false);
  const sections = useRef<Array<HTMLElement|null>>([]);
  const stage = useRef<HTMLDivElement>(null);
  const progress = useRef(0);
  const draw = useRef<(()=>void)|null>(null);
  const bindDraw = useCallback((invalidate:(()=>void)|null)=>{draw.current=invalidate;},[]);
  const current = chapter > 0 ? chapters[chapter-1] : null;
  const caption = current?.label ?? 'Warehouse overview';

  useEffect(()=>{
    const surface=stage.current;
    if(!surface) return;
    const observer=new IntersectionObserver(entries=>{
      if(entries.some(entry=>entry.isIntersecting)) {
        setNearStage(true);
        observer.disconnect();
      }
    },{rootMargin:'140px'});
    observer.observe(surface);
    return ()=>observer.disconnect();
  },[]);

  useEffect(()=>{
    let animation=0;
    const update=()=>{
      animation=0;
      const viewport=window.innerHeight;
      const phone=window.matchMedia('(max-width: 800px)').matches;
      const bounds=sections.current.flatMap((section,index)=>{
        if(!section) return [];
        const box=section.getBoundingClientRect();
        return [box.top+box.height*(phone ? .43 : index===0 ? .62 : .5)];
      });
      if(bounds.length!==chapters.length+1) return;
      const receiving=sections.current[1];
      if(phone && receiving) bounds[0]=bounds[1]-.76*receiving.offsetHeight;
      const step=stepAt(bounds,viewport*(phone ? .78 : .52));
      setChapter(Math.round(step));
      const scene=stage.current?.getBoundingClientRect();
      if(scene && scene.bottom>0 && scene.top<viewport) {
        progress.current=step;
        draw.current?.();
      }
    };
    const requestUpdate=()=>{
      if(!animation) animation=window.requestAnimationFrame(update);
    };
    requestUpdate();
    window.addEventListener('scroll',requestUpdate,{passive:true});
    window.addEventListener('resize',requestUpdate,{passive:true});
    return ()=>{
      window.cancelAnimationFrame(animation);
      window.removeEventListener('scroll',requestUpdate);
      window.removeEventListener('resize',requestUpdate);
    };
  },[]);

  return <div className="ns-tour-shell">
    <div className="ns-container ns-tour">
      <section className="ns-tour-hero" id="warehouse-overview" ref={element=>{sections.current[0]=element;}} aria-labelledby="hero-heading">
        <p className="ns-kicker"><span aria-hidden="true" /> NeuroStackX OS</p>
        <h1 id="hero-heading">From receiving<br/><em>to dispatch.</em></h1>
        <p className="ns-tour-lead">NeuroStackX is a warehouse management demo. Follow a batch from its first scan to dispatch, and see how inventory records, demand forecasts and a 3D simulator guide each step.</p>
        <div className="ns-tour-actions">
          <a className="ns-button ns-tour-primary" href="#how-it-works">Explore the 3D tour <ArrowDown size={18} aria-hidden="true" /></a>
          <Link className="ns-button ns-tour-secondary" href="/request-demo">Request demo <ArrowUpRight size={16} aria-hidden="true" /></Link>
        </div>
        <dl className="ns-tour-facts" aria-label="Demo workspace in numbers">
          <div><dt>Demo products</dt><dd>36</dd></div>
          <div><dt>Simulated AGVs</dt><dd>6</dd></div>
          <div><dt>Specialized agents</dt><dd>15</dd></div>
        </dl>
      </section>
      <div className="ns-tour-stage" ref={stage} data-chapter={chapter}>
        <figure className="ns-tour-figure" aria-label="Illustrated 3D warehouse floor">
          <div className="ns-tour-viewport">
            <Image src="/warehouse-aisle.webp" fill sizes="(max-width: 800px) 100vw, 58vw" alt="" preload
              className="ns-tour-poster" data-ready={ready} />
            {nearStage && <div className="ns-tour-canvas" aria-hidden="true">
              <CanvasBoundary onUnavailable={()=>setReady(false)}>
                <Scene progress={progress} onDraw={bindDraw} paused={paused||reduced} onReady={()=>setReady(true)} />
              </CanvasBoundary>
            </div>}
            <span className="ns-tour-simulation"><Box size={15} aria-hidden="true" /> Warehouse simulation</span>
          </div>
          <figcaption className="ns-tour-caption">
            <span className="ns-tour-coordinate" style={{color:current?.color}}><i aria-hidden="true" />{caption}</span>
            {ready&&!reduced && <button className="ns-tour-motion" type="button"
              onClick={()=>setPaused(value=>!value)} aria-label={paused?'Resume 3D motion':'Pause 3D motion'}>
              {paused?<Play size={15} aria-hidden="true" />:<Pause size={15} aria-hidden="true" />}
              {paused?'Resume':'Pause'}
            </button>}
          </figcaption>
        </figure>
        <nav className="ns-tour-nav" aria-label="Warehouse tour chapters">
          {chapters.map((step,index)=>
            <a key={step.id} href={index===0?'#how-it-works':'#tour-'+step.id} aria-current={chapter===index+1?'step':undefined}>
              <step.icon size={14} aria-hidden="true" />{step.label}
            </a>,
          )}
        </nav>
      </div>
      <div className="ns-tour-steps" aria-label="How the warehouse system was built">
        {chapters.map((step,index)=>
          <article key={step.id} id={index===0?'how-it-works':'tour-'+step.id}
            className="ns-tour-step" ref={element=>{sections.current[index+1]=element;}} data-current={chapter===index+1}>
            <div className="ns-tour-step-inner">
              <div className="ns-tour-step-label" style={{color:step.color}}>
                <span className="ns-tour-step-icon"><step.icon size={19} aria-hidden="true" /></span>{step.label}
              </div>
              <h2>{step.title}</h2>
              <p>{step.description}</p>
              <div className="ns-tour-build-note" style={{borderLeftColor:step.color}}>
                <h3>{step.detail}</h3>
                <p>{step.implementation}</p>
              </div>
            </div>
          </article>,
        )}
      </div>
    </div>
  </div>;
}
