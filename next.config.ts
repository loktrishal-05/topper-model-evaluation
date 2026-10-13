import type { NextConfig } from 'next';

const preview = process.env.NEXT_PUBLIC_FRONTEND_PREVIEW === 'true';
const config: NextConfig = {
  distDir: process.env.NODE_ENV === 'development' ? '.next-dev' : '.next',
  output: preview ? 'export' : undefined,
  experimental: { optimizePackageImports: ['@phosphor-icons/react'] },
  rewrites: preview ? undefined : async () => [
    { source: '/api/:path*', destination: `${process.env.API_URL || 'http://127.0.0.1:8001'}/api/:path*` },
  ],
};
export default config;
