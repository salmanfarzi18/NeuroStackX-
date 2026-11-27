export function apiBaseUrl(): string {
  return '/service';
}

export async function openWarehouseSocket(channel: 'telemetry' | 'iot', signal: AbortSignal): Promise<WebSocket> {
  const remote = process.env.NEXT_PUBLIC_NEUROSTACK_SOCKET_ORIGIN;
  const localPath = channel === 'telemetry' ? '/ws/telemetry' : '/service/iot/ws';
  const remotePath = channel === 'telemetry' ? '/ws/telemetry' : '/api/iot/ws';
  const url = new URL(remote ? remotePath : localPath, remote || window.location.origin);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  if (!remote) return new WebSocket(url);
  if (url.protocol !== 'wss:') throw new Error('Hosted telemetry requires HTTPS.');
  const result = await fetch(`${apiBaseUrl()}/auth/socket-ticket`, {
    method: 'POST', credentials: 'same-origin', cache: 'no-store', signal,
  });
  if (!result.ok) throw new Error('The telemetry session could not be opened.');
  const { ticket } = await result.json();
  signal.throwIfAborted();
  return new WebSocket(url, ['neurostack.telemetry.v1', ticket]);
}
