'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '../store/auth';

export default function Home() {
  const router = useRouter();
  const token = useAuthStore((state) => state.token);

  useEffect(() => {
    const storedToken = typeof window !== 'undefined' ? localStorage.getItem('token') : null;
    const activeToken = (storedToken && storedToken !== 'null' && storedToken !== 'undefined' && storedToken.trim() !== '')
      ? storedToken
      : token;

    if (!activeToken) {
      if (typeof window !== 'undefined') {
        window.location.replace('/login');
      } else {
        router.push('/login');
      }
    } else {
      if (typeof window !== 'undefined') {
        window.location.replace('/dashboard');
      } else {
        router.push('/dashboard');
      }
    }
  }, [token, router]);

  return (
    <div className="flex h-screen w-screen items-center justify-center bg-[var(--bg-app)] text-[var(--text-primary)]">
      <div className="flex flex-col items-center gap-3">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-[var(--primary-purple)]/30 border-t-[var(--primary-purple)]"></div>
        <p className="text-sm text-[var(--text-secondary)] font-medium">Initializing Decision Intelligence Platform...</p>
      </div>
    </div>
  );
}
