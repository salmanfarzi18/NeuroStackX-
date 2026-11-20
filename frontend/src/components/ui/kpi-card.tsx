'use client';

import React, { useEffect, useState } from 'react';
import { Sparkline } from './sparkline';
import { ArrowUpRight, ArrowDownRight, LucideIcon } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: number;
  prefix?: string;
  suffix?: string;
  isInteger?: boolean;
  change: number;
  sparklineData: number[];
  icon: LucideIcon;
  sparklineColor?: string;
  glowClass?: string;
}

export function KPICard({
  title,
  value,
  prefix = '',
  suffix = '',
  isInteger = false,
  change,
  sparklineData,
  icon: Icon,
  sparklineColor = '#7652E8',
  glowClass = '',
}: KPICardProps) {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    let start = 0;
    const end = value;
    if (start === end) {
      setDisplayValue(end);
      return;
    }

    const duration = 1200; // 1.2 second smooth countup
    const incrementTime = 16; // ~60fps
    const totalSteps = duration / incrementTime;
    const stepValue = (end - start) / totalSteps;

    const timer = setInterval(() => {
      start += stepValue;
      if ((stepValue > 0 && start >= end) || (stepValue < 0 && start <= end)) {
        clearInterval(timer);
        setDisplayValue(end);
      } else {
        setDisplayValue(start);
      }
    }, incrementTime);

    return () => clearInterval(timer);
  }, [value]);

  const formattedValue = isInteger 
    ? Math.floor(displayValue).toLocaleString()
    : displayValue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  const isPositive = change >= 0;

  return (
    <div className={`glass-card p-5 border border-[var(--border-app)] bg-[var(--bg-card)] rounded-2xl relative overflow-hidden transition-all duration-200 hover:-translate-y-0.5 shadow-xs hover:shadow-md ${glowClass}`}>
      <div className="flex justify-between items-start">
        <div>
          <span className="text-[11px] font-bold text-[var(--text-secondary)] uppercase tracking-wider block">{title}</span>
          <h3 className="text-2xl font-black text-[var(--text-primary)] tracking-tight mt-1.5 flex items-baseline font-mono">
            <span className="text-base font-medium text-[var(--text-muted)] mr-0.5">{prefix}</span>
            <span>{formattedValue}</span>
            <span className="text-sm font-medium text-[var(--text-muted)] ml-0.5">{suffix}</span>
          </h3>
        </div>
        <div className="p-2.5 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl text-[var(--text-secondary)] group-hover:text-[var(--primary-purple)] transition-colors shadow-2xs">
          <Icon size={18} />
        </div>
      </div>

      <div className="flex items-end justify-between mt-5 pt-3 border-t border-[var(--border-subtle)]">
        <div className="flex items-center gap-1.5">
          <span className={`inline-flex items-center gap-0.5 text-[11px] font-bold px-2 py-0.5 rounded-full border ${
            isPositive 
              ? 'bg-[var(--state-success-bg)] border-[var(--state-success-border)] text-[var(--state-success)]' 
              : 'bg-[var(--state-error-bg)] border-[var(--state-error-border)] text-[var(--state-error)]'
          }`}>
            {isPositive ? <ArrowUpRight size={12} /> : <ArrowDownRight size={12} />}
            <span>{isPositive ? '+' : ''}{change.toFixed(1)}%</span>
          </span>
          <span className="text-[10px] text-[var(--text-muted)] font-medium">vs benchmark</span>
        </div>
        <div className="opacity-85 hover:opacity-100 transition-opacity">
          <Sparkline data={sparklineData} color={sparklineColor} />
        </div>
      </div>
    </div>
  );
}
