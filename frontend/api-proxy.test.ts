import assert from 'node:assert/strict';
import http from 'node:http';
import test from 'node:test';
import express from 'express';
import { createApiProxyMiddleware } from './api-proxy.ts';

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
