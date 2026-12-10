'use client';

import dynamic from 'next/dynamic';
import Image from 'next/image';
import { Box, Maximize } from 'lucide-react';
import { Component, useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { chapters } from './warehouse-tour-content';
import './warehouse-tour.css';

const Scene = dynamic(() => import('./warehouse-tour-scene'), { ssr: false });
const motionMedia = '(prefers-reduced-motion: reduce)';

function subscribeToMotion(callback: () => void) {
  const query = window.matchMedia(motionMedia);
  query.addEventListener('change', callback);
  return () => query.removeEventListener('change', callback);
}

class CanvasBoundary extends Component<{ children: ReactNode; onUnavailable: () => void }, { unavailable: boolean }> {
  state = { unavailable: false };
  static getDerivedStateFromError() { return { unavailable: true }; }
  componentDidCatch() { this.props.onUnavailable(); }
  render() { return this.state.unavailable ? null : this.props.children; }
}

export function WarehouseTour() {
  const [chapter, setChapter] = useState(0);
  const [ready, setReady] = useState(false);
  const [nearStage, setNearStage] = useState(false);
  const stage = useRef<HTMLDivElement>(null);
  const selected = useRef(false);
  const progress = useRef(0);
  const draw = useRef<(() => void) | null>(null);
  const reduced = useSyncExternalStore(subscribeToMotion, () => window.matchMedia(motionMedia).matches, () => true);
  const bindDraw = useCallback((invalidate: (() => void) | null) => { draw.current = invalidate; }, []);
  const showModel = useCallback(() => setReady(true), []);
  const showPoster = useCallback(() => setReady(false), []);
  const current = chapters[chapter - 1];

  useEffect(() => {
    const surface = stage.current;
    if (!surface) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setNearStage(true);
        observer.disconnect();
      }
    }, { rootMargin: '120px' });
    observer.observe(surface);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (reduced || !nearStage) return;
    let frame = 0;
    const update = () => {
      frame = 0;
      const bounds = stage.current?.getBoundingClientRect();
      if (!bounds || selected.current || bounds.bottom < 0 || bounds.top > window.innerHeight) return;
      const travel = Math.max(0, Math.min(1, 1 - bounds.top / (window.innerHeight * .62)));
      progress.current = travel * .24;
      draw.current?.();
    };
    const schedule = () => {
      if (!frame && !selected.current) frame = window.requestAnimationFrame(update);
    };
    schedule();
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
    };
  }, [nearStage, reduced]);

  function selectChapter(index: number) {
    selected.current = true;
    progress.current = index;
    setChapter(index);
    draw.current?.();
  }

  return (
    <section className="ns-home-model ns-home-wrap" id="warehouse-model" aria-labelledby="model-heading">
      <div className="ns-home-stage" ref={stage}>
        <div className="ns-home-grid" aria-hidden="true" />
        <Image src="/warehouse-model.webp" fill sizes="(max-width: 720px) 100vw, 1152px" alt="" preload
          className="ns-home-poster" data-ready={ready} />
        {nearStage && <div className="ns-home-canvas" aria-hidden="true">
          <CanvasBoundary onUnavailable={showPoster}>
            <Scene progress={progress} onDraw={bindDraw} reducedMotion={reduced} onReady={showModel} />
          </CanvasBoundary>
        </div>}
        <div className="ns-home-stage-meta">
          <h2 id="model-heading"><Box size={17} aria-hidden="true" /> Warehouse model</h2>
          <span>Simulation</span>
        </div>
      </div>
      <div className="ns-home-controls" role="group" aria-label="Warehouse views">
        <button type="button" aria-pressed={chapter === 0} aria-controls="warehouse-view-detail" onClick={() => selectChapter(0)}>
          <Maximize size={16} aria-hidden="true" /> Overview
        </button>
        {chapters.map(({ id, label, icon: Icon }, index) => (
          <button type="button" key={id} aria-pressed={chapter === index + 1} aria-controls="warehouse-view-detail" onClick={() => selectChapter(index + 1)}>
            <Icon size={16} aria-hidden="true" /> {label}
          </button>
        ))}
      </div>
      <div className="ns-home-view" id="warehouse-view-detail" aria-live="polite" aria-atomic="true">
        <h3>{current?.title ?? 'One floor, five views'}</h3>
        <div>
          <p>{current?.description ?? 'Choose a view to follow what happens at each step, from checking a batch at receiving to reviewing how an order was dispatched.'}</p>
          {current && <p>{current.implementation}</p>}
        </div>
      </div>
    </section>
  );
}
