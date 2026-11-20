import React from 'react';

export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`shimmer rounded-xl bg-[var(--bg-hover)] ${className}`} />;
}
