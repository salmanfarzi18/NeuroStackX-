import { create } from 'zustand';

export interface WorkspaceUser {
  id: number;
  username: string;
  email: string;
  role: string;
}

interface AuthState {
  user: WorkspaceUser | null;
  setUser: (user: WorkspaceUser | null) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  setUser: user => set({ user }),
}));
