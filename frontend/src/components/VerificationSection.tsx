import React from 'react';
import { CheckCircle2, XCircle, ShieldCheck, GitBranch, Star, ArrowRight, ArrowLeft } from 'lucide-react';
import { VerifyRepoResponse } from '../types';

interface VerificationSectionProps {
  data: VerifyRepoResponse | null;
  onProceedToAnalyze: () => void;
  onBack: () => void;
  loading: boolean;
}

export const VerificationSection: React.FC<VerificationSectionProps> = ({
  data,
  onProceedToAnalyze,
  onBack,
  loading,
}) => {
  if (!data) return null;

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
              [STAGE 02] // VERIFICATION
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>{data.owner ? `${data.owner}/${data.repo_name}` : data.repo_name}</span>
              {data.valid ? (
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
              ) : (
                <span className="w-2.5 h-2.5 rounded-full bg-[#D71920] shadow-[0_0_8px_rgba(215,25,32,0.6)]" />
              )}
            </h2>
          </div>
        </div>

        {data.valid && (
          <button
            onClick={onProceedToAnalyze}
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
          >
            {loading ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span>Scanning Stack...</span>
              </>
            ) : (
              <>
                <span>Continue to Stack Analysis</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        )}
      </div>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Verification Message */}
        <div className={`p-4 rounded-xl text-xs font-mono border ${
          data.valid
            ? 'bg-neutral-50 text-neutral-900 border-black/15'
            : 'bg-rose-50 text-rose-900 border-rose-200'
        }`}>
          <div className="flex items-center gap-2 font-bold mb-1">
            <span className={`w-2 h-2 rounded-full ${data.valid ? 'bg-emerald-500' : 'bg-[#D71920]'}`} />
            <span className="uppercase text-black">{data.valid ? 'Verification Status: Passed' : 'Verification Status: Error'}</span>
          </div>
          <div className="text-neutral-600 pl-4">{data.message}</div>
        </div>

        {/* Diagnostic Metrics Matrix */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 space-y-1">
            <div className="flex items-center gap-2 text-xs font-mono text-neutral-500 uppercase font-medium">
              <ShieldCheck className="w-3.5 h-3.5 text-neutral-800" />
              <span>Security Perimeter</span>
            </div>
            <div className="text-sm font-mono font-bold text-black">
              No SSRF / Path Traversal
            </div>
            <div className="text-[11px] font-mono text-neutral-500">
              Private subnets & Zip bombs blocked
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 space-y-1">
            <div className="flex items-center gap-2 text-xs font-mono text-neutral-500 uppercase font-medium">
              <GitBranch className="w-3.5 h-3.5 text-neutral-800" />
              <span>Target Branch</span>
            </div>
            <div className="text-sm font-mono font-bold text-black">
              {data.default_branch || 'main'}
            </div>
            <div className="text-[11px] font-mono text-neutral-500">
              Project snapshot imported
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10 space-y-1">
            <div className="flex items-center gap-2 text-xs font-mono text-neutral-500 uppercase font-medium">
              <Star className="w-3.5 h-3.5 text-[#D71920]" />
              <span>Repository Size</span>
            </div>
            <div className="text-sm font-mono font-bold text-black tabular-nums">
              {data.size_kb > 0 ? `${data.size_kb.toLocaleString()} KB` : 'Local Workspace'}
            </div>
            <div className="text-[11px] font-mono text-neutral-500 tabular-nums">
              {data.stars > 0 ? `${data.stars.toLocaleString()} GitHub stars` : 'Clean archive payload'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
