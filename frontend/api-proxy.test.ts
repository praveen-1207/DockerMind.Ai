import assert from 'node:assert/strict';
import http from 'node:http';
import test from 'node:test';
import express from 'express';
import { createApiProxyMiddleware } from './api-proxy.ts';
import { spawnSync } from 'node:child_process';

test('Vercel config requires a Render origin and retains the full API suffix', () => {
  function evaluate(origin: string) {
    return spawnSync(process.execPath, ['--import', 'tsx', '--input-type=module', '-e',
      "import {config} from './vercel.ts'; console.log(JSON.stringify(config))"], {
      cwd: import.meta.dirname,
      encoding: 'utf8',
      timeout: 10000,
      env: { ...process.env, RENDER_API_ORIGIN: origin },
    });
  }
  for (const origin of ['', 'http://example.onrender.com', 'https://example.onrender.com/api']) {
    assert.match(evaluate(origin).stderr, /Set RENDER_API_ORIGIN/);
  }
  const result = evaluate('https://example.onrender.com/');
  assert.equal(result.status, 0, result.stderr);
  const config = JSON.parse(result.stdout);
  assert.equal(config.outputDirectory, 'dist');
  assert.deepEqual(config.rewrites, [
    {source: '/api/:path*', destination: 'https://example.onrender.com/api/:path*'},
  ]);
});

async function listen(server: http.Server): Promise<number> {
  await new Promise<void>((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  const address = server.address();
  assert.ok(address && typeof address !== 'string');
  return address.port;
}

async function close(server: http.Server): Promise<void> {
  await new Promise<void>((resolve, reject) => {
    server.close((error) => error ? reject(error) : resolve());
  });
}

async function startProxy(
  requireAccessAssertion: boolean,
  upstream: http.RequestListener,
) {
  const upstreamServer = http.createServer(upstream);
  const upstreamPort = await listen(upstreamServer);
  const app = express();
  app.use('/api', createApiProxyMiddleware(upstreamPort, requireAccessAssertion));
  const proxyServer = http.createServer(app);
  const proxyPort = await listen(proxyServer);

  return {
    url: `http://127.0.0.1:${proxyPort}`,
    close: async () => {
      await close(proxyServer);
      await close(upstreamServer);
    },
  };
}

test('local proxy omits an absent Cloudflare assertion and forwards the request', async () => {
  let upstreamAssertion: string | string[] | undefined;
  const proxy = await startProxy(false, (req, res) => {
    upstreamAssertion = req.headers['cf-access-jwt-assertion'];
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end('{"status":"ok"}');
  });

  try {
    const response = await fetch(`${proxy.url}/api/health`);
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), { status: 'ok' });
    assert.equal(upstreamAssertion, undefined);
  } finally {
    await proxy.close();
  }
});

test('production proxy rejects requests without a Cloudflare assertion', async () => {
  let upstreamReached = false;
  const proxy = await startProxy(true, (_req, res) => {
    upstreamReached = true;
    res.end('unexpected');
  });

  try {
    const response = await fetch(`${proxy.url}/api/health`);
    assert.equal(response.status, 401);
    assert.equal(upstreamReached, false);
  } finally {
    await proxy.close();
  }
});

test('production proxy forwards the assertion and POST body and preserves the response', async () => {
  let upstreamAssertion: string | string[] | undefined;
  let upstreamBody = '';
  const proxy = await startProxy(true, (req, res) => {
    upstreamAssertion = req.headers['cf-access-jwt-assertion'];
    req.setEncoding('utf8');
    req.on('data', (chunk) => { upstreamBody += chunk; });
    req.on('end', () => {
      res.writeHead(202, { 'content-type': 'application/json' });
      res.end('{"verified":true}');
    });
  });

  try {
    const response = await fetch(`${proxy.url}/api/repository/verify`, {
      method: 'POST',
      headers: {
        'cf-access-jwt-assertion': 'signed-test-token',
        'content-type': 'application/json',
      },
      body: '{"github_url":"https://example.com/repo"}',
    });
    assert.equal(response.status, 202);
    assert.deepEqual(await response.json(), { verified: true });
    assert.equal(upstreamAssertion, 'signed-test-token');
    assert.equal(upstreamBody, '{"github_url":"https://example.com/repo"}');
  } finally {
    await proxy.close();
  }
});

test('API client reports expired access and oversized requests', async (t) => {
  const { fetchHealth, uploadProjectZip } = await import('./src/services/api.ts');
  const mock = t.mock.method(globalThis, 'fetch', async () => new Response(null, {status: 401}));
  await assert.rejects(fetchHealth(), /Sign in/);
  mock.mock.mockImplementation(async () => new Response(null, {status: 413}));
  await assert.rejects(uploadProjectZip(new File(['example'], 'project.zip')), /upload limit/);
});

test('API client rejects an HTML fallback on the API route', async (t) => {
  const { fetchHealth } = await import('./src/services/api.ts');
  t.mock.method(globalThis, 'fetch', async () => new Response('<html/>'));
  await assert.rejects(fetchHealth(), /deployment route/);
});

test('private selection submits only the approved ID and rejects unexpected destinations', async (t) => {
  const { connectPrivateRepository } = await import('./src/services/api.ts');
  const mock = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({authorize: 'https://unrelated.invalid/login/oauth/authorize'}));
  await assert.rejects(connectPrivateRepository(42), /Invalid authorization destination/);
  const [url, init] = mock.mock.calls[0].arguments as unknown as [string, RequestInit];
  assert.equal(url, '/api/github/connect');
  assert.deepEqual(JSON.parse(String(init.body)), {repository_id: 42});
});
