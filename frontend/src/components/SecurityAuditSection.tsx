import React from 'react';
import { ShieldCheck, ShieldAlert, ArrowRight, ArrowLeft } from 'lucide-react';
import { SecurityAuditResponse } from '../types';

interface SecurityAuditSectionProps {
  canCheck: boolean;
  audit: SecurityAuditResponse | null;
  onProceedToBuild: () => void;
  onBack: () => void;
  loading: boolean;
}

export const SecurityAuditSection: React.FC<SecurityAuditSectionProps> = ({
  audit,
  canCheck,
  onProceedToBuild,
  onBack,
  loading,
}) => {
  if (!audit) return null;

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
              [STAGE 05] // SECURITY & HARDENING
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>Static Container Audit</span>
              {audit.passed ? (
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
              ) : (
                <span className="w-2.5 h-2.5 rounded-full bg-[#D71920] shadow-[0_0_8px_rgba(215,25,32,0.6)]" />
              )}
            </h2>
          </div>
        </div>

        <a className="text-sm underline" download="static-audit.json"
          href={'data:application/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(audit, null, 2))}>
          Download findings
        </a>
        {canCheck && <button
          onClick={onProceedToBuild}
          disabled={loading}
          className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
        >
          <span>Continue to static check</span>
          <ArrowRight className="w-4 h-4" />
        </button>}
      </div>
      <p className="mb-4 text-sm">Static rules only. No image build, runtime tests or compliance certification.
        {!canCheck && ' Build services are unavailable. Download findings here or return to the configuration for files.'}
      </p>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Score & Metric Strip */}
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-4">
          <div className="p-5 rounded-xl bg-neutral-50/90 border border-black/15 flex flex-col items-center justify-center sm:col-span-1 shadow-2xs">
            <div className={`text-4xl font-black font-mono tabular-nums ${audit.score >= 80 ? 'text-black' : 'text-[#D71920]'}`}>
              {audit.score}
            </div>
            <div className="text-[10px] font-mono font-bold uppercase tracking-widest text-neutral-500 mt-1">
              SCORE / 100
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 flex flex-col justify-center">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Critical</div>
            <div className={`text-2xl font-bold font-mono mt-0.5 tabular-nums ${audit.critical_count > 0 ? 'text-[#D71920]' : 'text-neutral-400'}`}>
              {audit.critical_count}
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 flex flex-col justify-center">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">High Risk</div>
            <div className={`text-2xl font-bold font-mono mt-0.5 tabular-nums ${audit.high_count > 0 ? 'text-[#D71920]' : 'text-neutral-400'}`}>
              {audit.high_count}
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 flex flex-col justify-center">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Medium</div>
            <div className="text-2xl font-bold font-mono text-neutral-800 mt-0.5 tabular-nums">
              {audit.medium_count}
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 flex flex-col justify-center">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Low / Info</div>
            <div className="text-2xl font-bold font-mono text-neutral-600 mt-0.5 tabular-nums">
              {audit.low_count}
            </div>
          </div>
        </div>

        {/* Findings List */}
        <div className="space-y-3">
          <div className="text-xs font-mono font-bold uppercase tracking-wider text-black">
            Audit Findings & Hardening Recommendations ({audit.issues.length})
          </div>

          {audit.issues.length === 0 ? (
            <div className="p-5 rounded-xl bg-emerald-50/80 border border-emerald-200 text-emerald-900 text-xs font-mono flex items-center gap-3">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shrink-0 shadow-2xs" />
              <span className="font-medium">No issues found by the enabled static rules. Review the files before use.</span>
            </div>
          ) : (
            audit.issues.map((issue, idx) => (
              <div
                key={idx}
                className="p-4 bg-neutral-50/90 border border-black/10 rounded-xl text-xs font-mono space-y-2 shadow-2xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded ${
                      issue.severity === 'critical' || issue.severity === 'high'
                        ? 'bg-[#D71920]/15 text-[#D71920] border border-[#D71920]/30'
                        : 'bg-neutral-200 text-neutral-800 border border-black/10'
                    }`}>
                      {issue.severity}
                    </span>
                    <span className="font-bold text-black">{issue.title}</span>
                    <span className="text-[10px] text-neutral-400">[{issue.rule_id}]</span>
                  </div>
                  {issue.line && (
                    <span className="text-neutral-500 text-[11px]">
                      {issue.file}:L{issue.line}
                    </span>
                  )}
                </div>
                <p className="text-neutral-600 leading-relaxed font-medium">{issue.description}</p>
                <div className="pt-1 text-[11px] text-black flex items-start gap-1">
                  <span className="text-[#D71920] font-bold shrink-0">SOLUTION:</span>
                  <span className="text-neutral-700 font-medium">{issue.recommendation}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
