'use client';

import { create } from 'zustand';

export type ThemeMode = 'light' | 'dark' | 'system';

interface ThemeState {
  theme: ThemeMode;
  resolvedTheme: 'light' | 'dark';
  mounted: boolean;
  setTheme: (theme: ThemeMode) => void;
  initTheme: () => (() => void) | undefined;
}

const getSystemTheme = (): 'light' | 'dark' => {
  if (typeof window === 'undefined') return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
};

const applyThemeToDOM = (resolved: 'light' | 'dark') => {
  if (typeof document === 'undefined') return;
  document.documentElement.classList.toggle('dark', resolved === 'dark');
};

export const useThemeStore = create<ThemeState>((set, get) => ({
  theme: 'dark',
  resolvedTheme: 'dark',
  mounted: false,

  initTheme: () => {
    if (typeof window === 'undefined') return;
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    let theme: ThemeMode = 'dark';
    try {
      const stored = localStorage.getItem('neurostack_theme');
      if (stored === 'light' || stored === 'system') theme = stored;
    } catch {
      // The workspace still uses its default when storage is blocked.
    }
    const resolved = theme === 'system' ? getSystemTheme() : theme;

    applyThemeToDOM(resolved);

    set({
      theme,
      resolvedTheme: resolved,
      mounted: true,
    });

    // Listen to OS preference changes
    const handleMediaChange = (e: MediaQueryListEvent) => {
      const currentTheme = get().theme;
      if (currentTheme === 'system') {
        const nextResolved = e.matches ? 'dark' : 'light';
        applyThemeToDOM(nextResolved);
        set({ resolvedTheme: nextResolved });
      }
    };

    mediaQuery.addEventListener('change', handleMediaChange);
    return () => mediaQuery.removeEventListener('change', handleMediaChange);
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

