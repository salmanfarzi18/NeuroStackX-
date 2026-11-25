import type { NextConfig } from "next";
import path from "node:path";

const nextConfig: NextConfig = {
  turbopack: { root: path.resolve(__dirname) },
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const backend = (process.env.NEUROSTACK_BACKEND_URL || 'http://127.0.0.1:8000/api').replace(/\/+$/, '');
    return [{ source: '/service/:path*', destination: backend + '/:path*' }];
  },
  experimental: {
    cpus: 1,
    workerThreads: false,
  },
};

export default nextConfig;
