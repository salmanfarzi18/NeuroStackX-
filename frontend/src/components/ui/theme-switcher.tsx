'use client';

import React, { useEffect, useState, useRef } from 'react';
import { useThemeStore, ThemeMode } from '../../store/theme';
import { Sun, Moon, Laptop, Check } from 'lucide-react';

export function ThemeSwitcher() {
  const { theme, resolvedTheme, setTheme, initTheme, mounted } = useThemeStore();
  const [open, setOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(initTheme, [initTheme]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  if (!mounted) {
    // Avoid hydration mismatch by rendering placeholder with identical dimensions
    return (
      <div className="w-8.5 h-8.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] opacity-60"></div>
    );
  }

  const options: { mode: ThemeMode; label: string; icon: React.ReactNode }[] = [
    { mode: 'light', label: 'Light', icon: <Sun size={14} className="text-amber-500" /> },
    { mode: 'dark', label: 'Dark', icon: <Moon size={14} className="text-[var(--primary-purple)]" /> },
    { mode: 'system', label: 'System', icon: <Laptop size={14} className="text-slate-400" /> },
  ];

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setOpen(!open)}
        className="p-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] hover:bg-[var(--bg-hover)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-all flex items-center justify-center cursor-pointer shadow-xs active:scale-95"
        title={`Current Theme: ${theme.toUpperCase()} (${resolvedTheme})`}
        aria-label="Toggle theme"
        aria-expanded={open}
      >
        {resolvedTheme === 'dark' ? (
          <Moon size={15} className="text-[var(--primary-purple)]" />
        ) : (
          <Sun size={15} className="text-amber-500" />
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-36 py-1.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-dropdown)] shadow-xl z-50 animate-in fade-in-50 zoom-in-95">
          <div className="px-3 py-1 text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider border-b border-[var(--border-app)] mb-1">
            Theme
          </div>
          {options.map((opt) => {
            const isSelected = theme === opt.mode;
            return (
              <button
                key={opt.mode}
                onClick={() => {
                  setTheme(opt.mode);
                  setOpen(false);
                }}
                className={`w-full px-3 py-1.5 text-xs flex items-center justify-between transition-colors cursor-pointer ${
                  isSelected
                    ? 'text-[var(--primary-purple)] font-semibold bg-[var(--primary-purple-subtle)]'
                    : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
                }`}
              >
                <div className="flex items-center gap-2">
                  {opt.icon}
                  <span>{opt.label}</span>
                </div>
                {isSelected && <Check size={13} className="text-[var(--primary-purple)]" />}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

