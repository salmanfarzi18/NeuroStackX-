'use client';

import { useThemeStore } from '../../store/theme';

export function useChartTheme() {
  const resolvedTheme = useThemeStore((state) => state.resolvedTheme);
  const isDark = resolvedTheme === 'dark';

  return {
    isDark,
    gridStroke: isDark ? 'rgba(55, 65, 81, 0.55)' : 'rgba(226, 232, 240, 0.8)',
    axisStroke: isDark ? '#9CA3AF' : '#64748B',
    tickFill: isDark ? '#9CA3AF' : '#64748B',
    tooltipStyle: {
      backgroundColor: isDark ? '#1F2937' : '#FFFFFF',
      borderColor: isDark ? '#374151' : '#E2E8F0',
      borderRadius: '10px',
      color: isDark ? '#F9FAFB' : '#172033',
      fontSize: '12px',
      boxShadow: isDark
        ? '0 10px 25px -5px rgba(0, 0, 0, 0.5)'
        : '0 10px 25px -5px rgba(15, 23, 42, 0.1)',
    },
    tooltipItemStyle: {
      color: isDark ? '#F9FAFB' : '#172033',
    },
    tooltipLabelStyle: {
      color: isDark ? '#B4C0D0' : '#475569',
      fontWeight: 600,
      marginBottom: '2px',
    },
    legendStyle: {
      fontSize: '11px',
      color: isDark ? '#B4C0D0' : '#475569',
    },
    pieCellStroke: isDark ? '#1F2937' : '#FFFFFF',
    colors: isDark
      ? ['#A78BFA', '#38BDF8', '#F472B6', '#FBBF24', '#60A5FA', '#4ADE80']
      : ['#7652E8', '#0369A1', '#BE185D', '#B45309', '#2563EB', '#15803D'],
  };
}

