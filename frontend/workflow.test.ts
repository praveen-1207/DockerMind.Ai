import assert from 'node:assert/strict';
import http from 'node:http';
import { once } from 'node:events';
import express from 'express';
import JSZip from 'jszip';
import { createApiProxyMiddleware } from './api-proxy.ts';
import { uploadProjectZip, analyzeProject, generateDockerConfig, runSecurityAudit } from './src/services/api.ts';

// Run via scripts/check_workflow.py, which owns a disposable local API server.
const port = Number(process.env.TEST_API_PORT);
assert.ok(port > 0);
const app = express();
app.use('/api', createApiProxyMiddleware(port, false));
const server = http.createServer(app);
server.listen(0, '127.0.0.1');
await once(server, 'listening');
const address = server.address();
assert.ok(address && typeof address === 'object');
const request = globalThis.fetch;
globalThis.fetch = (path, options) => request(new URL(String(path), 'http://127.0.0.1:' + address.port), options);

try {
  const zip = new JSZip();
  zip.file('requirements.txt', 'fastapi');
  zip.file('main.py', 'from fastapi import FastAPI');
  const file = new File([await zip.generateAsync({type: 'blob'})], 'demo.zip');
  const { session_id } = await uploadProjectZip(file);
  const analysis = await analyzeProject(session_id);
  assert.equal(analysis.language, 'Python');
  const config = await generateDockerConfig({sessionId: session_id});
  assert.match(config.dockerfile, /FROM python/);
  const audit = await runSecurityAudit(session_id, config.dockerfile, config.dockerignore);
  assert.ok(Array.isArray(audit.issues));
  console.log('Client -> Express -> FastAPI upload, analysis, generation and audit passed.');
} finally {
  globalThis.fetch = request;
  server.close();
}
