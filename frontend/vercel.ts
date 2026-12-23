// Resolve the upstream at deployment time. Keep browser requests same-origin.
const origin = process.env.RENDER_API_ORIGIN?.trim().replace(/\/$/, '');
if (!origin || !/^https:\/\/[a-z0-9-]+\.onrender\.com$/.test(origin)) {
  throw new Error('Set RENDER_API_ORIGIN to https://<service>.onrender.com');
}

export const config = {
  framework: 'vite',
  installCommand: 'npm ci --include=dev',
  buildCommand: 'npm run lint && npm run build',
  outputDirectory: 'dist',
  rewrites: [
    { source: '/api/:path*', destination: `${origin}/api/:path*` },
  ],
  headers: [
    { source: '/(.*)', headers: [
      { key: 'Content-Security-Policy', value: "frame-ancestors 'none'; base-uri 'self'; form-action 'self'" },
      { key: 'Referrer-Policy', value: 'no-referrer' },
      { key: 'X-Content-Type-Options', value: 'nosniff' },
    ] },
    { source: '/api/:path*', headers: [{ key: 'Cache-Control', value: 'private, no-store' }] },
  ],
};
