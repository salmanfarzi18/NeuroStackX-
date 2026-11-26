'use client';

import { useThemeStore } from '../../store/theme';

export function useChartTheme() {
  const resolvedTheme = useThemeStore((state) => state.resolvedTheme);
  const isDark = resolvedTheme === 'dark';

  return {
    isDark,
    gridStroke: 'var(--chart-grid)',
    axisStroke: 'var(--chart-axis)',
    tickFill: 'var(--chart-axis)',
    tooltipStyle: {
      backgroundColor: 'var(--chart-tooltip-bg)',
      borderColor: 'var(--chart-tooltip-border)',
      borderRadius: '10px',
      color: 'var(--chart-tooltip-text)',
      fontSize: '12px',
      boxShadow: isDark
        ? '0 10px 25px -5px rgba(0, 0, 0, 0.5)'
        : '0 10px 25px -5px rgba(15, 23, 42, 0.1)',
    },
    tooltipItemStyle: {
      color: 'var(--chart-tooltip-text)',
    },
    tooltipLabelStyle: {
      color: 'var(--text-secondary)',
      fontWeight: 600,
      marginBottom: '2px',
    },
    legendStyle: {
      fontSize: '11px',
      color: 'var(--text-secondary)',
    },
    pieCellStroke: 'var(--bg-card)',
    colors: isDark
      ? ['#a8b9fa', '#91e5fd', '#f472b6', '#fbbf24', '#60a5fa', '#4ade80']
      : ['#3655bd', '#0e7490', '#be185d', '#b45309', '#2563eb', '#15803d'],
  };
}

