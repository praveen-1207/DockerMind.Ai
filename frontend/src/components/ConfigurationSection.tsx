import React, { useState } from 'react';
import { Layers, ShieldCheck, Download, ArrowRight, ArrowLeft, RefreshCw, FileArchive } from 'lucide-react';
import JSZip from 'jszip';
import { DockerConfigResponse } from '../types';
import { CodeViewer } from './CodeViewer';

interface ConfigurationSectionProps {
  config: DockerConfigResponse | null;
  privateSnapshot?: boolean;
  onProceedToAudit: () => void;
  onBack: () => void;
  onReconfigure: (options: {
    useMultistage: boolean;
    nonRoot: boolean;
    includeCompose: boolean;
  }) => void;
  loading: boolean;
}

export const ConfigurationSection: React.FC<ConfigurationSectionProps> = ({
  config,
  privateSnapshot,
  onProceedToAudit,
  onBack,
  onReconfigure,
  loading,
}) => {
  const [useMultistage, setUseMultistage] = useState(true);
  const [nonRoot, setNonRoot] = useState(true);
  const [includeCompose, setIncludeCompose] = useState(true);
  const [zipping, setZipping] = useState(false);
  const [zipError, setZipError] = useState('');
  if (!config) return null;

  const files = [
    { name: 'Dockerfile', content: config.dockerfile, language: 'dockerfile' },
    { name: '.dockerignore', content: config.dockerignore, language: 'text' },
  ];

  if (config.docker_compose) {
    files.push({ name: 'docker-compose.yml', content: config.docker_compose, language: 'yaml' });
  }

  const handleDownloadZip = async () => {
    try {
      setZipError('');
      setZipping(true);
      const zip = new JSZip();
      files.forEach((file) => {
        zip.file(file.name, file.content);
      });
      const blob = await zip.generateAsync({ type: 'blob' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dockmind-config-${config.session_id}.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      setZipError('Archive creation failed. Download files individually.');
    } finally {
      setZipping(false);
    }
  };

  const handleApplyToggles = () => {
    onReconfigure({
      useMultistage,
      nonRoot,
      includeCompose,
    });
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      {/* Stage Header */}
      <div className="flex flex-wrap gap-3 items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-2 rounded-xl bg-neutral-100 border border-black/10 hover:border-black/20 text-neutral-600 hover:text-black transition-all cursor-pointer flex items-center gap-1.5 text-xs font-mono font-medium shadow-2xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>BACK</span>
          </button>
          <div>
            <div className="text-xs font-mono text-neutral-500 uppercase tracking-widest font-semibold">
              [STAGE 04] // DOCKER SPECIFICATIONS
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>Production Container Bundle</span>
              <span className="text-xs font-mono text-neutral-500 font-semibold">({config.base_image})</span>
            </h2>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={handleDownloadZip}
            disabled={zipping}
            className="px-4 py-2.5 rounded-xl bg-neutral-100 hover:bg-neutral-200/80 text-black text-xs font-mono font-bold flex items-center gap-2 border border-black/15 transition-all cursor-pointer shadow-2xs"
          >
            <FileArchive className="w-3.5 h-3.5 text-[#D71920]" />
            <span>{zipping ? 'ZIPPING...' : 'ZIP BUNDLE'}</span>
          </button>

          <button
            onClick={onProceedToAudit}
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
          >
            {loading ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span>Auditing...</span>
              </>
            ) : (
              <>
                <span>Run Security Audit</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </div>

      {zipError && <p role="alert">{zipError}</p>}
      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Toggle Bar */}
        <div className="bg-neutral-100/90 rounded-xl p-4 border border-black/10 flex flex-wrap items-center justify-between gap-4 text-xs font-mono">
          <div className="flex flex-wrap items-center gap-6">
            <label className="flex items-center gap-2.5 text-neutral-800 hover:text-black cursor-pointer select-none font-medium">
              <input
                type="checkbox"
                disabled={!config.dockerfile.includes('npm run build')}
                checked={useMultistage && config.dockerfile.includes('npm run build')}
                onChange={(e) => setUseMultistage(e.target.checked)}
                className="rounded border-black/20 text-[#D71920] focus:ring-[#D71920] w-4 h-4 bg-white"
              />
              <span className="uppercase tracking-wider">Multi-Stage Build</span>
            </label>

            <label className="flex items-center gap-2.5 text-neutral-800 hover:text-black cursor-pointer select-none font-medium">
              <input
                type="checkbox"
                disabled={privateSnapshot}
                checked={nonRoot}
                onChange={(e) => setNonRoot(e.target.checked)}
                className="rounded border-black/20 text-[#D71920] focus:ring-[#D71920] w-4 h-4 bg-white"
              />
              <span className="uppercase tracking-wider">Prefer non-root user</span>
            </label>

            <label className="flex items-center gap-2.5 text-neutral-800 hover:text-black cursor-pointer select-none font-medium">
              <input
                type="checkbox"
                checked={includeCompose}
                onChange={(e) => setIncludeCompose(e.target.checked)}
                className="rounded border-black/20 text-[#D71920] focus:ring-[#D71920] w-4 h-4 bg-white"
              />
              <span className="uppercase tracking-wider">docker-compose.yml</span>
            </label>
          </div>

          <button
            type="button"
            onClick={handleApplyToggles}
            className="text-xs font-mono font-bold text-[#D71920] hover:text-black flex items-center gap-1.5 cursor-pointer uppercase transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Apply Options</span>
          </button>
        </div>

        {/* Strategy Notes */}
        {config.strategy_notes.length > 0 && (
          <div className="space-y-1.5 p-4 rounded-xl bg-neutral-50/80 border border-black/10 font-mono text-xs text-neutral-700">
            {config.strategy_notes.map((note, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <span className="text-[#D71920] font-bold">✓</span>
                <span className="font-medium">{note}</span>
              </div>
            ))}
          </div>
        )}

        {/* Tabbed Code Viewer */}
        <CodeViewer files={files} />
      </div>
    </div>
  );
};
