import type { NextConfig } from "next";
import path from "node:path";

const backend = (process.env.NEUROSTACK_BACKEND_URL || 'http://127.0.0.1:8000/api').replace(/\/+$/, '');
if (process.env.VERCEL_ENV === 'production' && !process.env.NEUROSTACK_BACKEND_URL?.startsWith('https://')) {
  throw new Error('Set NEUROSTACK_BACKEND_URL to the deployed HTTPS API base before deploying.');
}

const nextConfig: NextConfig = {
  poweredByHeader: false,
  turbopack: { root: path.resolve(__dirname) },
  skipTrailingSlashRedirect: true,
  transpilePackages: ['three'],
  async redirects() {
    return [{
      source: '/',
      has: [{type: 'cookie', key: 'neurostack_session'}],
      destination: '/command-center',
      permanent: false,
    }];
  },
  async rewrites() {
    return [
      { source: '/service/:path*', destination: backend + '/:path*' },
      { source: '/ws/telemetry', destination: backend + '/ws/telemetry' },
    ];
  },
  async headers() {
    return [{
      source: '/:path*',
      headers: [
        { key: 'X-Content-Type-Options', value: 'nosniff' },
        { key: 'X-Frame-Options', value: 'DENY' },
        { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
        { key: 'Permissions-Policy', value: 'camera=(self), microphone=(), geolocation=()' },
      ],
    }];
  },
  experimental: {
    cpus: 1,
    workerThreads: false,
  },
};

export default nextConfig;
