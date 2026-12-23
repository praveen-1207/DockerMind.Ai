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

// This tab only. Do not persist personal codes in storage, cookies or URLs.
let accessCode = '';

export class AccessRequired extends Error {}
export class AccessLocked extends Error {}

export function signOut() {
  accessCode = '';
  window.location.reload();
}

async function apiFetch(path: string, options: RequestInit = {}, type = 'application/json', code = accessCode) {
  if (!path.startsWith('/api/')) throw new Error('Invalid API path.');
  const headers = new Headers(options.headers);
  if (code) {
    if (typeof window !== 'undefined' && !window.isSecureContext) {
      throw new AccessLocked('HTTPS is required to sign in.');
    }
    headers.set('Authorization', 'Bearer ' + code);
  }
  const response = await fetch(path, { ...options, headers, redirect: 'error', signal: AbortSignal.timeout(90000) });
  if (response.status === 401 || response.headers.get('X-DockerMind-Access') === 'locked') {
    if (accessCode) signOut();
    if (response.status === 503) throw new AccessLocked('Staging access has not been configured.');
    if (response.headers.get('WWW-Authenticate')?.startsWith('Bearer')) {
      throw new AccessRequired('Sign in with a valid access code.');
    }
    throw new Error('Sign in through your organization and retry.');
  }
  if (response.status === 413) throw new Error('Request exceeds the upload limit.');
  if (response.ok && response.status !== 204 && !response.headers.get('content-type')?.includes(type)) {
    throw new Error('API returned an unexpected response. Check the deployment route.');
  }
  return response;
}

export const SAMPLE_PROJECTS = [
  {
    name: 'Hello World',
    url: 'https://github.com/octocat/Hello-World',
    type: 'Repository inspection',
    badge: 'Sample',
  },
  {
    name: 'Express',
    url: 'https://github.com/expressjs/express',
    type: 'JavaScript library',
    badge: 'JavaScript',
  },
];

export async function fetchHealth(code = accessCode): Promise<HealthStatus> {
  const res = await apiFetch('/api/health', {}, 'application/json', code);
  if (!res.ok) throw new Error(`Health check failed: ${res.statusText}`);
  const health = await res.json();
  accessCode = code;
  return health;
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

export async function requestAdvice(sessionId: string): Promise<string> {
  const res = await apiFetch('/api/project/advice', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId }),
  });
  const result = await res.json();
  if (!res.ok) throw new Error(result.detail || 'AI unavailable');
  return result.advice;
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

export async function downloadReportZip(sessionId: string) {
  const res = await apiFetch('/api/report/' + encodeURIComponent(sessionId) + '/download-zip', {}, 'application/zip');
  if (!res.ok) throw new Error('Download unavailable.');
  return res.blob();
}

export async function listPrivateRepositories(): Promise<{ id: number; name: string }[]> {
  const response = await apiFetch('/api/github/repositories', {cache: 'no-store'});
  if (!response.ok) throw new Error('Repository list unavailable.');
  return response.json();
}

export async function connectPrivateRepository(id: number) {
  const response = await apiFetch('/api/github/connect', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({repository_id: id}),
  });
  if (!response.ok) throw new Error('Repository unavailable.');
  const url = new URL((await response.json()).authorize);
  if (url.origin !== 'https://github.com' || url.pathname !== '/login/oauth/authorize'
      || url.username || url.password) throw new Error('Invalid authorization destination.');
  window.location.assign(url.href);
}

export async function deleteWorkspace(id: string) {
  const response = await apiFetch('/api/project/' + encodeURIComponent(id), {method: 'DELETE'});
  if (!response.ok && response.status !== 404) throw new Error('Workspace removal failed.');
}
