import React, { useState, useEffect, useRef } from 'react';
import {
  HealthStatus,
  VerifyRepoResponse,
  ProjectAnalysisResponse,
  DockerConfigResponse,
  SecurityAuditResponse,
  BuildStatusResponse,
  AutoFixResponse,
  FinalReportResponse,
} from './types';
import {
  fetchHealth,
  verifyRepository,
  uploadProjectZip,
  analyzeProject,
  generateDockerConfig,
  runSecurityAudit,
  triggerBuild,
  pollBuildLogs,
  cancelBuild,
  requestAutoFix,
  fetchFinalReport,
} from './services/api';
import { PrivateRepository } from './components/PrivateRepository';
import { deleteWorkspace } from './services/api';
import { Navbar } from './components/Navbar';
import { EngineStatusModal } from './components/EngineStatusModal';
import { GuideModal } from './components/GuideModal';
import { ProgressTracker, WorkflowStage } from './components/ProgressTracker';
import { HeroSection } from './components/HeroSection';
import { VerificationSection } from './components/VerificationSection';
import { AnalysisSection } from './components/AnalysisSection';
import { ConfigurationSection } from './components/ConfigurationSection';
import { SecurityAuditSection } from './components/SecurityAuditSection';
import { BuildSection } from './components/BuildSection';
import { AutoFixSection } from './components/AutoFixSection';
import { FinalReportSection } from './components/FinalReportSection';
import { AlertCircle } from 'lucide-react';

export default function App() {
  // System Health & Modals
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthModalOpen, setHealthModalOpen] = useState(false);
  const [guideModalOpen, setGuideModalOpen] = useState(false);
  const [healthLoading, setHealthLoading] = useState(false);

  // Screen-by-Screen Navigation State (No downward scrolling!)
  const [activeStage, setActiveStage] = useState<WorkflowStage>('input');
  const [maxUnlockedStage, setMaxUnlockedStage] = useState<WorkflowStage>('input');

  // Session & Loading
  const [sessionId, setSessionId] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const verificationInFlightRef = useRef(false);

  // Stage Artifacts
  const [verifyData, setVerifyData] = useState<VerifyRepoResponse | null>(null);
  const [analysisData, setAnalysisData] = useState<ProjectAnalysisResponse | null>(null);
  const [configData, setConfigData] = useState<DockerConfigResponse | null>(null);
  const [auditData, setAuditData] = useState<SecurityAuditResponse | null>(null);
  const [buildStatus, setBuildStatus] = useState<BuildStatusResponse | null>(null);
  const [autoFixData, setAutoFixData] = useState<AutoFixResponse | null>(null);
  const [reportData, setReportData] = useState<FinalReportResponse | null>(null);

  // Polling ref for build logs
  const buildPollingRef = useRef<NodeJS.Timeout | null>(null);
  const currentBuildIdRef = useRef<string | null>(null);

  const stageOrder: WorkflowStage[] = [
    'input',
    'verified',
    'analyzed',
    'configured',
    'audited',
    'building',
    'fixing',
    'reported',
  ];

  const updateMaxUnlocked = (newStage: WorkflowStage) => {
    const newIdx = stageOrder.indexOf(newStage === 'fixing' ? 'building' : newStage);
    const maxIdx = stageOrder.indexOf(maxUnlockedStage === 'fixing' ? 'building' : maxUnlockedStage);
    if (newIdx > maxIdx) {
      setMaxUnlockedStage(newStage);
    }
  };

  // Load Initial Health
  const loadHealth = async () => {
    try {
      setHealthLoading(true);
      const data = await fetchHealth();
      setHealth(data);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : 'API unavailable. Retry from engine status.');
    } finally {
      setHealthLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
    const result = window.location.hash;
    if (!result.startsWith('#github-')) return;
    window.history.replaceState(null, '', window.location.pathname);
    const match = /^#github-project=([a-f0-9]{32})$/.exec(result);
    if (!match) {
      setGeneralError('Private import failed. Check GitHub access, repository limits and authorization expiry.');
      return;
    }
    setLoading(true);
    analyzeProject(match[1]).then(data => {
      if (!data.private_snapshot) throw new Error();
      setSessionId(data.session_id);
      setAnalysisData(data);
      setActiveStage('analyzed');
      setMaxUnlockedStage('analyzed');
    }).catch(() => setGeneralError('Private session unavailable. Reconnect to GitHub.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const closeDialogs = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setGuideModalOpen(false);
        setHealthModalOpen(false);
      }
    };
    window.addEventListener('keydown', closeDialogs);
    return () => window.removeEventListener('keydown', closeDialogs);
  }, []);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (buildPollingRef.current) clearInterval(buildPollingRef.current);
    };
  }, []);

  // Stage 1 -> 2: Verify GitHub URL
  const handleVerifyUrl = async (url: string) => {
    if (verificationInFlightRef.current) return;
    verificationInFlightRef.current = true;
    try {
      setLoading(true);
      setGeneralError(null);
      handleReset();
      const res = await verifyRepository(url);
      setVerifyData(res);
      setSessionId(res.valid ? res.session_id : '');
      setActiveStage('verified');
      setMaxUnlockedStage(res.valid ? 'verified' : 'input');
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to verify GitHub repository.');
    } finally {
      verificationInFlightRef.current = false;
      setLoading(false);
    }
  };

  // Stage 1 -> 2: Upload ZIP
  const handleUploadZip = async (file: File) => {
    if (verificationInFlightRef.current) return;
    if (!/\.zip$/i.test(file.name) || !file.size || file.size > 50 * 1024 ** 2) {
      setGeneralError('Select a non-empty ZIP up to 50 MiB.');
      return;
    }
    verificationInFlightRef.current = true;
    handleReset();
    try {
      setLoading(true);
      setGeneralError(null);
      const res = await uploadProjectZip(file);
      setSessionId(res.session_id);
      setVerifyData({
        valid: true,
        repo_name: res.project_name,
        owner: 'Local Archive',
        stars: 0,
        size_kb: Math.round(res.total_size_bytes / 1024),
        default_branch: 'archive',
        accessible: true,
        message: res.message,
        session_id: res.session_id,
      });
      setActiveStage('verified');
      updateMaxUnlocked('verified');
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to upload ZIP archive.');
    } finally {
      verificationInFlightRef.current = false;
      setLoading(false);
    }
  };

  // Stage 2 -> 3: Run Project Analysis
  const handleRunAnalysis = async () => {
    if (!sessionId) return;
    try {
      setLoading(true);
      setGeneralError(null);
      const res = await analyzeProject(sessionId);
      setAnalysisData(res);
      setActiveStage('analyzed');
      updateMaxUnlocked('analyzed');
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to analyze project structure.');
    } finally {
      setLoading(false);
    }
  };

  // Stage 3 -> 4: Generate Docker Configuration
  const handleGenerateConfig = async (overrides?: {
    port?: number;
    startupCommand?: string;
    useMultistage?: boolean;
    nonRoot?: boolean;
    includeCompose?: boolean;
  }) => {
    if (!sessionId) return;
    try {
      setLoading(true);
      setGeneralError(null);
      const res = await generateDockerConfig({
        sessionId,
        portOverride: overrides?.port,
        startupCommandOverride: overrides?.startupCommand,
        useMultistage: overrides?.useMultistage ?? true,
        nonRoot: overrides?.nonRoot ?? true,
        includeCompose: overrides?.includeCompose ?? true,
      });
      setMaxUnlockedStage('configured');
      setBuildStatus(null);
      setReportData(null);
      setAuditData(null);
      setAutoFixData(null);
      setConfigData(res);
      setActiveStage('configured');
      updateMaxUnlocked('configured');
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to generate Docker configuration.');
    } finally {
      setLoading(false);
    }
  };

  // Stage 4 -> 5: Run Security Audit
  const handleRunSecurityAudit = async (original = false) => {
    if (!sessionId || (!original && !configData)) return;
    try {
      setLoading(true);
      setGeneralError(null);
      const res = await runSecurityAudit(
        sessionId,
        original ? undefined : configData?.dockerfile,
        original ? undefined : configData?.dockerignore
      );
      setAuditData(res);
      if (original) {
        setActiveStage('audited');
        return;
      }
      setActiveStage('audited');
      updateMaxUnlocked('audited');
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to run Docker security audit.');
    } finally {
      setLoading(false);
    }
  };

  // Stage 5 -> 6: Start Docker Build
  const handleStartBuild = async (imageTag: string, simulateFailure: boolean) => {
    if (!sessionId) return;
    try {
      setGeneralError(null);
      if (buildPollingRef.current) clearInterval(buildPollingRef.current);

      const res = await triggerBuild(sessionId, imageTag, simulateFailure);
      const buildId = res.build_id;
      currentBuildIdRef.current = buildId;

      setActiveStage('building');
      updateMaxUnlocked('building');

      // Poll build logs
      let polling = false;
      buildPollingRef.current = setInterval(async () => {
        if (polling) return;
        polling = true;
        try {
          const status = await pollBuildLogs(buildId);
          if (currentBuildIdRef.current !== buildId) return;
          setBuildStatus(status);

          if (status.status === 'success') {
            if (buildPollingRef.current) clearInterval(buildPollingRef.current);
            const report = await fetchFinalReport(buildId);
            setReportData(report);
            setActiveStage('reported');
            updateMaxUnlocked('reported');
          } else if (status.status === 'failed') {
            if (buildPollingRef.current) clearInterval(buildPollingRef.current);
            try {
              const fix = await requestAutoFix(buildId, sessionId, false);
              setAutoFixData(fix);
              setActiveStage('fixing');
            } catch (fixErr) {
              setGeneralError('AI diagnostics unavailable. Review the static log.');
            }
          } else if (status.status === 'cancelled') {
            if (buildPollingRef.current) clearInterval(buildPollingRef.current);
          }
        } catch (pollErr) {
          if (buildPollingRef.current) clearInterval(buildPollingRef.current);
          setGeneralError('Unable to fetch check results. Retry the check.');
        } finally {
          polling = false;
        }
      }, 700);
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to start Docker build process.');
    }
  };

  // Cancel Build
  const handleCancelBuild = async () => {
    if (!currentBuildIdRef.current) return;
    try {
      await cancelBuild(currentBuildIdRef.current);
      setBuildStatus(await pollBuildLogs(currentBuildIdRef.current));
      if (buildPollingRef.current) clearInterval(buildPollingRef.current);
    } catch (err) {
      setGeneralError('Could not cancel the check.');
    }
  };

  // Apply Auto-Fix
  const handleApplyAutoFix = async () => {
    if (!currentBuildIdRef.current || !sessionId) return;
    try {
      setLoading(true);
      const res = await requestAutoFix(currentBuildIdRef.current, sessionId, true);
      setAutoFixData(res);

      if (res.applied) {
        await handleStartBuild(buildStatus?.image_name || 'dockmind-project:latest', true);
      }
    } catch (err: any) {
      setGeneralError(err.message || 'Failed to apply automated fix.');
    } finally {
      setLoading(false);
    }
  };

  // Reset Workflow
  const handleReset = () => {
    if (buildPollingRef.current) clearInterval(buildPollingRef.current);
    currentBuildIdRef.current = null;
    setActiveStage('input');
    setMaxUnlockedStage('input');
    setSessionId('');
    setVerifyData(null);
    setAnalysisData(null);
    setConfigData(null);
    setAuditData(null);
    setBuildStatus(null);
    setAutoFixData(null);
    setReportData(null);
    setGeneralError(null);
  };

  return (
    <div className="min-h-screen bg-white text-neutral-900 flex flex-col font-sans selection:bg-[#D71920]/20 selection:text-[#D71920] nothing-grid">
      {/* Top Navbar */}
      <Navbar
        health={health}
        onOpenHealthModal={() => setHealthModalOpen(true)}
        onOpenHelpModal={() => setGuideModalOpen(true)}
      />

      {/* Engine Status Diagnostic Modal */}
      <EngineStatusModal
        isOpen={healthModalOpen}
        onClose={() => setHealthModalOpen(false)}
        health={health}
        onRefresh={loadHealth}
        loading={healthLoading}
      />

      {/* Guide Specification Modal */}
      <GuideModal
        isOpen={guideModalOpen}
        onClose={() => setGuideModalOpen(false)}
      />

      {/* Main Dedicated Stage Viewport */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-4 flex flex-col">
        {/* Error Notification Banner */}
        {generalError && (
          <div className="my-3 p-4 rounded-xl bg-rose-50 border border-[#D71920]/40 text-rose-900 text-xs font-mono flex items-center justify-between gap-3 animate-fade-in shadow-xs">
            <div className="flex items-center gap-2 font-bold">
              <AlertCircle className="w-4 h-4 shrink-0 text-[#D71920]" />
              <span role="alert">{generalError}</span>
            </div>
            <button
              onClick={() => setGeneralError(null)}
              className="text-xs uppercase px-2.5 py-1 rounded bg-white hover:bg-neutral-100 text-neutral-800 border border-black/10 cursor-pointer font-bold"
            >
              DISMISS
            </button>
          </div>
        )}

        {/* Top Segmented Stage Stepper (Always accessible to switch between completed screens) */}
        {sessionId && analysisData?.private_snapshot && (
          <aside className="mx-auto max-w-4xl p-4 rounded-xl border my-4 text-sm">
            Private snapshot. Source discarded. File names and dependencies withheld.
            Template commands are assumptions. Session expires after 15 minutes.
            <button className="ml-3 underline" disabled={loading} onClick={async () => {
              if (!window.confirm('Remove the temporary analysis and generated files?')) return;
              try {
                await deleteWorkspace(sessionId);
                handleReset();
              } catch { setGeneralError('Unable to remove the session. Retry shortly.'); }
            }}>Remove workspace</button>
          </aside>
        )}
        {sessionId && !analysisData?.private_snapshot && (
          <ProgressTracker
            currentStage={activeStage}
            maxUnlockedStage={maxUnlockedStage}
            onSelectStage={(stage) => setActiveStage(stage)}
          />
        )}

        {/* DEDICATED STAGE VIEW (Only the currently selected stage is active!) */}
        <div className="flex-1 flex flex-col justify-center">
          {activeStage === 'input' && health?.private_import_available && <PrivateRepository disabled={loading} />}
          {activeStage === 'input' && (
            <HeroSection
              onVerifyUrl={handleVerifyUrl}
              onUploadZip={handleUploadZip}
              loading={loading}
            />
          )}

          {activeStage === 'verified' && verifyData && (
            <VerificationSection
              data={verifyData}
              onProceedToAnalyze={handleRunAnalysis}
              onBack={() => setActiveStage('input')}
              loading={loading}
            />
          )}

          {activeStage === 'analyzed' && analysisData && (
            <>
            {analysisData.has_dockerfile && !configData && (
              <button className="underline py-3" disabled={loading} onClick={() => handleRunSecurityAudit(true)}>
                {loading ? 'Processing...' : 'Audit original Dockerfile before generating files'}
              </button>
            )}
            <AnalysisSection
              data={analysisData}
              onProceedToConfig={handleGenerateConfig}
              onBack={() => analysisData.private_snapshot ? handleReset() : setActiveStage('verified')}
              loading={loading}
            />
            </>
          )}

          {activeStage === 'configured' && configData && (
            <ConfigurationSection
              config={configData}
              privateSnapshot={analysisData?.private_snapshot}
              onProceedToAudit={() => handleRunSecurityAudit()}
              onBack={() => setActiveStage('analyzed')}
              onReconfigure={handleGenerateConfig}
              loading={loading}
            />
          )}

          {activeStage === 'audited' && auditData && (
            <SecurityAuditSection
              canCheck={Boolean(health?.static_check_available && configData)}
              audit={auditData}
              onProceedToBuild={() => {
                setActiveStage('building');
                updateMaxUnlocked('building');
              }}
              onBack={() => setActiveStage(configData ? 'configured' : 'analyzed')}
              loading={loading}
            />
          )}

          {activeStage === 'building' && (
            <BuildSection
              status={buildStatus}
              onStartBuild={handleStartBuild}
              onCancelBuild={handleCancelBuild}
              onProceedToFix={() => setActiveStage('fixing')}
              onProceedToReport={() => setActiveStage('reported')}
              onBack={() => setActiveStage('audited')}
              isBuilding={buildStatus?.status === 'building'}
            />
          )}

          {activeStage === 'fixing' && autoFixData && (
            <AutoFixSection
              fixData={autoFixData}
              onApplyFix={handleApplyAutoFix}
              onDismiss={() => setActiveStage('building')}
              loading={loading}
            />
          )}

          {activeStage === 'reported' && reportData && (
            <FinalReportSection
              report={reportData}
              onReset={handleReset}
              onBack={() => setActiveStage('building')}
            />
          )}
        </div>
      </main>

      {/* Minimalist Nothing White Edition Footer */}
      <footer className="border-t border-black/10 bg-neutral-50/80 py-5 text-xs font-mono text-neutral-500 text-center">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-[#D71920]" />
            <span className="text-black font-bold tracking-wider">DOCKMIND (AI)</span>
            <span className="text-neutral-400">/</span>
            <span>ZERO-COST CONTAINER PLATFORM</span>
          </div>
          <div className="flex flex-wrap justify-center items-center gap-2 text-neutral-600 font-medium">
            <span>PYTHON 3.12</span>
            <span className="text-neutral-300">·</span>
            <span>{health?.ai_provider?.toUpperCase() || 'AI'}</span>
            <span className="text-neutral-300">·</span>
            <span>NOTHING WHITE EDITION</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
