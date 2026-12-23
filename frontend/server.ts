import { existsSync, readFileSync } from 'node:fs';
import { parseEnv } from 'node:util';
import express from 'express';
import { spawn, ChildProcess } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';
import { createApiProxyMiddleware } from './api-proxy.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');

const app = express();
const PORT = process.env.PORT ? parseInt(process.env.PORT, 10) : 3000;
const FASTAPI_PORT = 8001;
const IS_PRODUCTION = process.env.NODE_ENV?.toLowerCase() === 'production';

// Spawn Python 3.12 FastAPI Backend as a managed child process
let pythonProcess: ChildProcess | null = null;

function startFastApiBackend() {
  const venvPython = path.resolve(REPO_ROOT, '.venv/bin/python');
  const pythonCmd = process.platform === 'win32'
    ? path.resolve(REPO_ROOT, '.venv', 'Scripts', 'python.exe')
    : venvPython;

  console.log(`[DockMind Server] Launching Python 3.12 FastAPI backend on port ${FASTAPI_PORT}...`);

  const envPath = path.join(REPO_ROOT, 'backend', '.env');
  const local = !IS_PRODUCTION && existsSync(envPath) ? parseEnv(readFileSync(envPath, 'utf8')) : {};
  const backendSettings = Object.fromEntries(Object.entries(local).filter(([key]) =>
    ['AI_PROVIDER', 'GROQ_API_KEY', 'GROQ_MODEL', 'DEMO_MODE', 'DEMO_BUILDS_ENABLED',
     'DOCKMIND_ACCESS_HASHES', 'CLOUDFLARE_ACCESS_ENABLED', 'CLOUDFLARE_ACCESS_TEAM_DOMAIN',
     'CLOUDFLARE_ACCESS_AUD', 'DEMO_ALLOWED_EMAILS'].includes(key)
  ));

  const backendEnv = { ...backendSettings, ...process.env, PYTHONPATH: REPO_ROOT };
  pythonProcess = spawn(
    pythonCmd,
    ['-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', String(FASTAPI_PORT)],
    {
      cwd: REPO_ROOT,
      env: backendEnv,
      stdio: ['ignore', 'pipe', 'pipe'],
    }
  );

  pythonProcess.stdout?.on('data', (data) => {
    const text = data.toString().trim();
    if (text) console.log(`[FastAPI] ${text}`);
  });

  pythonProcess.stderr?.on('data', (data) => {
    const text = data.toString().trim();
    if (text) console.error(`[FastAPI Error] ${text}`);
  });

  pythonProcess.on('exit', (code, signal) => {
    console.log(`[FastAPI] Process exited with code ${code} / signal ${signal}`);
  });
  const enabled = process.env.CLOUDFLARE_ACCESS_ENABLED ?? backendSettings.CLOUDFLARE_ACCESS_ENABLED ?? '';
  return ['true', '1', 'yes', 'on'].includes(enabled.trim().toLowerCase());
}

// Clean up child process on exit
process.on('SIGINT', () => {
  if (pythonProcess) pythonProcess.kill();
  process.exit();
});
process.on('SIGTERM', () => {
  if (pythonProcess) pythonProcess.kill();
  process.exit();
});

const requireAccessAssertion = startFastApiBackend();

// FastAPI always verifies the configured authentication mechanism.
app.use(
  '/api',
  createApiProxyMiddleware(FASTAPI_PORT, requireAccessAssertion),
);

async function startServer() {
  if (!IS_PRODUCTION) {
    // Vite middleware for development
    const { createServer } = await import('vite');
    const vite = await createServer({
      server: {
        middlewareMode: true,
        hmr: process.env.DISABLE_HMR !== 'true',
        watch: process.env.DISABLE_HMR === 'true' ? null : {},
      },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    // Serve static files in production
    app.use(express.static(path.resolve(__dirname, 'dist')));
    app.get('*', (req, res) => {
      res.sendFile(path.resolve(__dirname, 'dist', 'index.html'));
    });
  }

  app.listen(PORT, '127.0.0.1', () => {
    console.log(`[DockMind AI] Server running at http://127.0.0.1:${PORT}`);
  });
}

startServer();
