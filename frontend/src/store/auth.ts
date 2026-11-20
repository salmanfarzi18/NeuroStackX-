import { create } from 'zustand';

interface User {
  id: number;
  username: string;
  email: string;
  role: string;
}

interface AuthState {
  token: string | null;
  user: User | null;
  setToken: (token: string | null) => void;
  setUser: (user: User | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => {
  const isClient = typeof window !== 'undefined';
  let initialToken: string | null = null;
  let initialUser: User | null = null;

  if (isClient) {
    try {
      const storedToken = localStorage.getItem('token');
      if (storedToken && storedToken !== 'null' && storedToken !== 'undefined' && storedToken.trim() !== '') {
        initialToken = storedToken;
      } else {
        localStorage.removeItem('token');
      }

      const storedUser = localStorage.getItem('user');
      if (storedUser && storedUser !== 'null' && storedUser !== 'undefined') {
        const parsed = JSON.parse(storedUser);
        if (parsed && typeof parsed === 'object' && parsed.username) {
          initialUser = parsed;
        } else {
          localStorage.removeItem('user');
        }
      } else {
        localStorage.removeItem('user');
      }
    } catch {
      initialToken = null;
      initialUser = null;
      try {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      } catch {}
    }
  }

  return {
    token: initialToken,
    user: initialUser,
    setToken: (token) => {
      if (token && token !== 'null' && token !== 'undefined' && token.trim() !== '') {
        localStorage.setItem('token', token);
        set({ token });
      } else {
        localStorage.removeItem('token');
        set({ token: null });
      }
    },
    setUser: (user) => {
      if (user && typeof user === 'object' && user.username) {
        localStorage.setItem('user', JSON.stringify(user));
        set({ user });
      } else {
        localStorage.removeItem('user');
        set({ user: null });
      }
    },
    logout: () => {
      try {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      } catch {}
      set({ token: null, user: null });
    },
  };
});
