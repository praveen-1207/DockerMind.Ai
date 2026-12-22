import {
  HealthStatus,
  VerifyRepoResponse,
  UploadResponse,
  ProjectAnalysisResponse,
  DockerConfigResponse,
  SecurityAuditResponse,
  BuildStatusResponse,
  AutoFixResponse,
  FinalReportResponse,
} from '../types';

async function apiFetch(path: string, options: RequestInit = {}) {
  const response = await fetch(path, { ...options, signal: AbortSignal.timeout(90000) });
  if (response.status === 401 || response.redirected) throw new Error('Sign in through Cloudflare Access and retry.');
  if (response.status === 413) throw new Error('Request exceeds the upload limit.');
  if (response.ok && !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('API returned an unexpected response. Check the deployment route.');
  }
  return response;
}

export const SAMPLE_PROJECTS = [
  {
    name: 'FastAPI Microservice',
    url: 'https://github.com/tiangolo/fastapi',
    type: 'Python 3.12 / FastAPI',
    badge: 'Python',
  },
  {
    name: 'Flask REST API',
    url: 'https://github.com/pallets/flask',
    type: 'Python 3.12 / Flask',
    badge: 'Python',
  },
  {
    name: 'Express Web API',
    url: 'https://github.com/expressjs/express',
    type: 'Node.js / Express',
    badge: 'JavaScript',
  },
  {
    name: 'Vite React Template',
    url: 'https://github.com/vitejs/vite',
    type: 'TypeScript / Vite',
    badge: 'TypeScript',
  },
];

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await apiFetch('/api/health');
  if (!res.ok) throw new Error(`Health check failed: ${res.statusText}`);
  return res.json();
}

export async function verifyRepository(githubUrl: string): Promise<VerifyRepoResponse> {
  const res = await apiFetch('/api/repository/verify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ github_url: githubUrl }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }));
    throw new Error(err.detail || err.message || 'Verification failed');
  }
  return res.json();
}

export async function uploadProjectZip(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await apiFetch('/api/project/upload', {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function analyzeProject(sessionId: string): Promise<ProjectAnalysisResponse> {
  const res = await apiFetch('/api/project/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Analysis failed');
  }
  return res.json();
}

export async function generateDockerConfig(params: {
  sessionId: string;
  baseImageOverride?: string;
  portOverride?: number;
  startupCommandOverride?: string;
  includeCompose?: boolean;
  useMultistage?: boolean;
  nonRoot?: boolean;
}): Promise<DockerConfigResponse> {
  const res = await apiFetch('/api/docker/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: params.sessionId,
      base_image_override: params.baseImageOverride || null,
      port_override: params.portOverride || null,
      startup_command_override: params.startupCommandOverride || null,
      include_compose: params.includeCompose ?? true,
      use_multistage: params.useMultistage ?? true,
      non_root: params.nonRoot ?? true,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Configuration generation failed');
  }
  return res.json();
}

export async function runSecurityAudit(
  sessionId: string,
  dockerfile?: string,
  dockerignore?: string
): Promise<SecurityAuditResponse> {
  const res = await apiFetch('/api/docker/security-audit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      dockerfile: dockerfile || '',
      dockerignore: dockerignore || '',
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Security audit failed');
  }
  return res.json();
}

export async function triggerBuild(
  sessionId: string,
  imageTag?: string,
  simulateBuild: boolean = false
): Promise<{ build_id: string; session_id: string }> {
  const res = await apiFetch('/api/docker/build', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      image_tag: imageTag || null,
      simulate_build: simulateBuild,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Build start failed');
  }
  return res.json();
}

export async function pollBuildLogs(buildId: string): Promise<BuildStatusResponse> {
  const res = await apiFetch(`/api/docker/build/${buildId}/logs`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Log fetch failed');
  }
  return res.json();
}

export async function cancelBuild(buildId: string): Promise<{ cancelled: boolean }> {
  const res = await apiFetch(`/api/docker/build/${buildId}/cancel`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to cancel build');
  return res.json();
}

export async function requestAutoFix(
  buildId: string,
  sessionId: string,
  applyFix: boolean
): Promise<AutoFixResponse> {
  const res = await apiFetch(`/api/docker/build/${buildId}/fix`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      build_id: buildId,
      session_id: sessionId,
      apply_fix: applyFix,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Auto-fix request failed');
  }
  return res.json();
}

export async function fetchFinalReport(buildId: string): Promise<FinalReportResponse> {
  const res = await apiFetch(`/api/report/${buildId}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Report fetch failed');
  }
  return res.json();
}

export function getDownloadZipUrl(sessionId: string): string {
  return `/api/report/${sessionId}/download-zip`;
}
