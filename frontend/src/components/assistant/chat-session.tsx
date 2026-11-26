'use client';

import { createContext, useContext, useRef, useState, type ReactNode } from 'react';

export type ChatMode = 'warehouse' | 'general';
export type ChatAction = 'inventory' | 'recommendations' | 'expiry' | 'forecasts' | 'incidents';
export type Message = {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  sources?: string[];
  actions?: ChatAction[];
  provider?: string;
  failed?: boolean;
};

function useChatState() {
  const [mode, setMode] = useState<ChatMode>('warehouse');
  const [conversations, setConversations] = useState<Record<ChatMode, Message[]>>({ warehouse: [], general: [] });
  const [sending, setSending] = useState(false);
  const inFlight = useRef(false);
  const nextId = useRef(0);

  function beginSend() {
    if (inFlight.current) return null;
    inFlight.current = true;
    setSending(true);
    return String(++nextId.current);
  }

  function finishSend() {
    inFlight.current = false;
    setSending(false);
  }

  return { mode, setMode, conversations, setConversations, sending, beginSend, finishSend };
}

const ChatSession = createContext<ReturnType<typeof useChatState> | null>(null);

export function WorkspaceChatSession({ children }: { children: ReactNode }) {
  return <ChatSession.Provider value={useChatState()}>{children}</ChatSession.Provider>;
}

export function useWorkspaceChatSession() {
  const session = useContext(ChatSession);
  if (!session) throw new Error('The assistant requires a signed-in workspace.');
  return session;
}
