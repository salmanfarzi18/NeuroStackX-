'use client';

import { create } from 'zustand';

export type ThemeMode = 'light' | 'dark' | 'system';

interface ThemeState {
  theme: ThemeMode;
  resolvedTheme: 'light' | 'dark';
  mounted: boolean;
  setTheme: (theme: ThemeMode) => void;
  initTheme: () => void;
}

const getSystemTheme = (): 'light' | 'dark' => {
  if (typeof window === 'undefined') return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
};

const applyThemeToDOM = (resolved: 'light' | 'dark') => {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  if (resolved === 'dark') {
    root.classList.add('dark');
    root.style.colorScheme = 'dark';
  } else {
    root.classList.remove('dark');
    root.style.colorScheme = 'light';
  }
};

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: 'system',
  resolvedTheme: 'light',
  mounted: false,

  initTheme: () => {
    if (typeof window === 'undefined') return;
    const stored = (localStorage.getItem('neurostack_theme') as ThemeMode) || 'system';
    const system = getSystemTheme();
    const resolved = stored === 'system' ? system : stored;

    applyThemeToDOM(resolved);

    set({
      theme: stored,
      resolvedTheme: resolved,
      mounted: true,
    });

    // Listen to OS preference changes
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const handleMediaChange = (e: MediaQueryListEvent) => {
      const currentTheme = get().theme;
      if (currentTheme === 'system') {
        const nextResolved = e.matches ? 'dark' : 'light';
        applyThemeToDOM(nextResolved);
        set({ resolvedTheme: nextResolved });
      }
    };

    mediaQuery.addEventListener('change', handleMediaChange);
  },

  setTheme: (theme: ThemeMode) => {
    if (typeof window !== 'undefined') {
      try {
        localStorage.setItem('neurostack_theme', theme);
      } catch (e) {
        console.warn('Failed to save theme to localStorage', e);
      }
    }

    const resolved = theme === 'system' ? getSystemTheme() : theme;
    applyThemeToDOM(resolved);

    set({
      theme,
      resolvedTheme: resolved,
    });
  },
}));

