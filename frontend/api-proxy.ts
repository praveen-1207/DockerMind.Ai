import http from 'http';

export function createApiProxyMiddleware(
  fastApiPort: number,
  requireAccessAssertion: boolean,
) {
  return (req: http.IncomingMessage & { originalUrl: string }, res: http.ServerResponse) => {
    const assertion = req.headers['cf-access-jwt-assertion'];
    if (
      requireAccessAssertion &&
      (typeof assertion !== 'string' || assertion.trim().length === 0)
    ) {
      res.writeHead(401, { 'content-type': 'application/json' });
      res.end(JSON.stringify({
        error: 'Cloudflare Access authentication is required.',
      }));
      return;
    }

    const headers: http.OutgoingHttpHeaders = {
      ...req.headers,
      host: `127.0.0.1:${fastApiPort}`,
    };
    delete headers['cf-access-authenticated-user-email'];
    if (requireAccessAssertion && typeof assertion === 'string') {
      headers['cf-access-jwt-assertion'] = assertion;
    } else {
      delete headers['cf-access-jwt-assertion'];
    }

    const proxyReq = http.request({
      hostname: '127.0.0.1',
      port: fastApiPort,
      path: req.originalUrl,
      method: req.method,
      headers,
    }, (proxyRes) => {
      res.writeHead(proxyRes.statusCode || 500, proxyRes.headers);
      proxyRes.pipe(res);
    });

    proxyReq.on('error', (err) => {
      console.error('[Proxy Error]', err.message);
      if (!res.headersSent) {
        res.writeHead(502, { 'content-type': 'application/json' });
        res.end(JSON.stringify({
          error: 'FastAPI Backend Not Ready',
          message: 'The Python 3.12 backend is currently initializing. Please try again in 2 seconds.',
        }));
      }
    });

    req.pipe(proxyReq);
  };
}
