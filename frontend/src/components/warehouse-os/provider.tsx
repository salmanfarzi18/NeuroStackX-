'use client';

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { fetchAPI } from '@/lib/api';
import { openWarehouseSocket } from '@/lib/api-origin';
import { useAuthStore } from '@/store/auth';
import type { WarehouseSnapshot } from './types';

type Connection = 'connecting' | 'live' | 'polling' | 'offline';
type Command = (endpoint: string, body?: object, method?: 'POST' | 'PUT') => Promise<boolean>;
const WarehouseContext = createContext<{
  snapshot: WarehouseSnapshot | null; connection: Connection; busy: string | null; error: string | null;
  canOperate: boolean; command: Command; clearError: () => void;
} | null>(null);

export function WarehouseOSProvider({ children }: { children: ReactNode }) {
  const [snapshot, setSnapshot] = useState<WarehouseSnapshot | null>(null);
  const [connection, setConnection] = useState<Connection>('connecting');
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inFlight = useRef(false);
  const role = useAuthStore(state => state.user?.role);
  const canOperate = role === 'manager' || role === 'admin';
  const update = useCallback((incoming: WarehouseSnapshot) => {
    setSnapshot(previous => !previous || incoming.version >= previous.version ? incoming : previous);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let closed = false;
    let ws: WebSocket | null = null;
    let reconnect: ReturnType<typeof setTimeout> | undefined;
    let retries = 0;
    let received = false;
    let lastFrame = 0;
    let polling = false;
    async function pull() {
      if (received || closed || polling) return;
      polling = true;
      try {
        const data: WarehouseSnapshot = await fetchAPI('/warehouse-os/state');
        if (!closed && !received) {
          update(data);
          setConnection('polling');
        }
      } catch {
        if (!closed && !received) setConnection('offline');
      } finally {
        polling = false;
      }
    }
    function scheduleReconnect() {
      if (closed) return;
      received = false;
      void pull();
      reconnect = setTimeout(connect, Math.min(8000, 1250 * 2 ** retries++));
    }
    async function connect() {
      if (closed) return;
      try {
        ws = await openWarehouseSocket('telemetry', controller.signal);
      } catch {
        scheduleReconnect();
        return;
      }
      if (closed) {
        ws.close();
        return;
      }
      ws.onmessage = event => {
        if (closed) return;
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'snapshot' && data.mode === 'simulation') {
            retries = 0;
            received = true;
            lastFrame = Date.now();
            update(data);
            setConnection('live');
          }
        } catch {
          ws?.close();
        }
      };
      ws.onclose = scheduleReconnect;
    }
    void connect();
    void pull();
    const poll = setInterval(pull, 4500);
    const heartbeat = setInterval(() => {
      if (ws?.readyState === WebSocket.OPEN) {
        if (received && Date.now() - lastFrame > 7000) ws.close();
        else ws.send(JSON.stringify({ type: 'ping' }));
      }
    }, 6000);
    return () => {
      closed = true;
      controller.abort();
      clearInterval(poll);
      clearInterval(heartbeat);
      clearTimeout(reconnect);
      ws?.close();
    };
  }, [update]);

  const command: Command = async (endpoint, body, method = 'POST') => {
    if (!canOperate || inFlight.current) return false;
    inFlight.current = true;
    setBusy(endpoint);
    setError(null);
    try {
      const result = await fetchAPI(endpoint, {
        method, body: body ? JSON.stringify(body) : undefined,
        headers: { 'Idempotency-Key': window.crypto.randomUUID() },
      });
      update(result.snapshot);
      return true;
    } catch (error) {
      setError(error instanceof Error ? error.message : 'The warehouse action could not be completed.');
      return false;
    } finally {
      setBusy(null);
      inFlight.current = false;
    }
  };

  return <WarehouseContext.Provider value={{ snapshot, connection, command, busy, error, canOperate, clearError: () => setError(null) }}>
    {children}
  </WarehouseContext.Provider>;
}

export function useWarehouseOS() {
  const context = useContext(WarehouseContext);
  if (!context) throw new Error('Warehouse OS views need a telemetry provider.');
  return context;
}
