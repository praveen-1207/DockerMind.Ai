import http from 'http';

export function createApiProxyMiddleware(
  fastApiPort: number,
) {
  return (req: http.IncomingMessage & { originalUrl: string }, res: http.ServerResponse) => {
    const headers: http.OutgoingHttpHeaders = {
      ...req.headers,
      host: `127.0.0.1:${fastApiPort}`,
    };
    delete headers['cf-access-authenticated-user-email'];
    delete headers['cf-access-jwt-assertion'];
    delete headers.authorization;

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
