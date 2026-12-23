import React, { useState } from 'react';
import { Download, Copy, Check, RotateCcw, FileText, ArrowLeft } from 'lucide-react';
import { FinalReportResponse } from '../types';
import { downloadReportZip } from '../services/api';

interface FinalReportSectionProps {
  report: FinalReportResponse | null;
  onReset: () => void;
  onBack: () => void;
}

export const FinalReportSection: React.FC<FinalReportSectionProps> = ({
  report,
  onReset,
  onBack,
}) => {
  const [copiedBuild, setCopiedBuild] = useState(false);
  const [copiedRun, setCopiedRun] = useState(false);
  const [downloadFailed, setDownloadFailed] = useState(false);
  if (!report) return null;

  const handleCopyBuild = () => {
    navigator.clipboard.writeText(report.docker_build_command);
    setCopiedBuild(true);
    setTimeout(() => setCopiedBuild(false), 2000);
  };

  const handleCopyRun = () => {
    navigator.clipboard.writeText(report.docker_run_command);
    setCopiedRun(true);
    setTimeout(() => setCopiedRun(false), 2000);
  };

  const handleDownloadMarkdown = () => {
    const blob = new Blob([report.markdown_summary], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `DOCKER_REPORT_${report.project_name.toLowerCase()}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      <p>Static check only. Review all files before running any commands in an isolated environment.</p>
      {/* Stage Header */}
      <div className="flex flex-wrap gap-3 items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-2 rounded-xl bg-neutral-100 border border-black/10 hover:border-black/20 text-neutral-600 hover:text-black transition-all cursor-pointer flex items-center gap-1.5 text-xs font-mono font-medium shadow-2xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back</span>
          </button>
          <div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>{report.project_name} static report</span>
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
            </h2>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {downloadFailed && <p role="alert">Download unavailable. Retry later.</p>}
          <button
            onClick={async () => {
              setDownloadFailed(false);
              try {
                const url = URL.createObjectURL(await downloadReportZip(report.session_id));
                const link = document.createElement('a');
                link.href = url;
                link.download = 'docker-config.zip';
                link.click();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
              } catch { setDownloadFailed(true); }
            }}
            className="px-5 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Download Config ZIP</span>
          </button>

          <button
            type="button"
            onClick={onReset}
            className="px-4 py-2.5 rounded-xl bg-neutral-100 hover:bg-neutral-200/80 text-black text-xs font-mono font-bold border border-black/15 transition-colors flex items-center gap-1.5 cursor-pointer shadow-2xs"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>New Project</span>
          </button>
        </div>
      </div>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Metric Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Stack</div>
            <div className="text-base font-bold text-black font-mono mt-1 truncate">{report.framework}</div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Check time</div>
            <div className="text-base font-bold text-black font-mono mt-1 tabular-nums">
              {report.build_duration_seconds.toFixed(2)}s
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Security Findings</div>
            <div className="text-base font-bold text-[#D71920] font-mono mt-1 tabular-nums">
              {report.security_findings_count} Audited
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Artifacts Generated</div>
            <div className="text-base font-bold text-black font-mono mt-1 tabular-nums">
              {report.generated_files.length} Files
            </div>
          </div>
        </div>

        {/* Ready to Run Shell Commands */}
        <div className="space-y-3">
          <div className="text-xs font-mono font-bold uppercase tracking-wider text-black">
            // Ready-to-Run Shell Commands:
          </div>

          {/* Build Command */}
          <div className="p-3.5 rounded-xl bg-neutral-100 border border-black/10 font-mono text-xs flex items-center justify-between gap-3 shadow-2xs">
            <div className="flex items-center gap-2 overflow-x-auto text-neutral-800 scrollbar-none font-medium">
              <span className="text-neutral-400 select-none font-bold">$</span>
              <span className="text-black font-bold whitespace-nowrap">{report.docker_build_command}</span>
            </div>
            <button
              onClick={handleCopyBuild}
              className="p-1.5 text-neutral-600 hover:text-black rounded bg-white hover:bg-neutral-50 border border-black/15 transition-colors shrink-0 cursor-pointer shadow-2xs"
              title="Copy"
            >
              {copiedBuild ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>

          {/* Run Command */}
          <div className="p-3.5 rounded-xl bg-neutral-100 border border-black/10 font-mono text-xs flex items-center justify-between gap-3 shadow-2xs">
            <div className="flex items-center gap-2 overflow-x-auto text-neutral-800 scrollbar-none font-medium">
              <span className="text-neutral-400 select-none font-bold">$</span>
              <span className="text-[#D71920] font-bold whitespace-nowrap">{report.docker_run_command}</span>
            </div>
            <button
              onClick={handleCopyRun}
              className="p-1.5 text-neutral-600 hover:text-black rounded bg-white hover:bg-neutral-50 border border-black/15 transition-colors shrink-0 cursor-pointer shadow-2xs"
              title="Copy"
            >
              {copiedRun ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Markdown Document Preview */}
        <div className="p-5 rounded-xl bg-neutral-50/90 border border-black/10 text-xs font-mono space-y-3">
          <div className="flex items-center justify-between pb-2 border-b border-black/10">
            <span className="font-bold text-black uppercase flex items-center gap-2">
              <FileText className="w-4 h-4 text-neutral-500" />
              <span>DOCKER_REPORT.md</span>
            </span>
            <button
              onClick={handleDownloadMarkdown}
              className="text-[#D71920] hover:text-[#b8141a] flex items-center gap-1.5 cursor-pointer uppercase font-bold"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Save Markdown</span>
            </button>
          </div>
          <pre className="text-neutral-600 text-[11px] max-h-48 overflow-y-auto whitespace-pre-wrap leading-relaxed select-text font-medium">
            {report.markdown_summary}
          </pre>
        </div>
      </div>
    </div>
  );
};
