export function apiBaseUrl(): string {
  return '/service';
}

export function warehouseSocketUrl(): string {
  const url = new URL('/service/iot/ws', window.location.origin);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  return url.href;
}
