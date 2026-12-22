import React from 'react';
import { Wrench, CheckCircle, ArrowLeft, FileDiff, AlertTriangle } from 'lucide-react';
import { AutoFixResponse } from '../types';

interface AutoFixSectionProps {
  fixData: AutoFixResponse | null;
  onApplyFix: () => void;
  onDismiss: () => void;
  loading: boolean;
}

export const AutoFixSection: React.FC<AutoFixSectionProps> = ({
  fixData,
  onApplyFix,
  onDismiss,
  loading,
}) => {
  if (!fixData) return null;

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      {/* Stage Header */}
      <div className="flex flex-wrap gap-3 items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <button
            onClick={onDismiss}
            className="p-2 rounded-xl bg-neutral-100 border border-black/10 hover:border-black/20 text-neutral-600 hover:text-black transition-all cursor-pointer flex items-center gap-1.5 text-xs font-mono font-medium shadow-2xs"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>BACK TO LOGS</span>
          </button>
          <div>
            <div className="text-xs font-mono text-[#D71920] uppercase tracking-widest font-bold">
              [AI AUTO-FIX] // ATTEMPT {fixData.attempt_number} OF {fixData.max_attempts}
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>{fixData.error_summary}</span>
            </h2>
          </div>
        </div>

        <button
          type="button"
          onClick={onApplyFix}
          disabled={loading || fixData.applied || !fixData.original_snippet || !fixData.replacement_snippet || fixData.remaining_attempts <= 0}
          className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer disabled:opacity-50"
        >
          {loading ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              <span>Applying Patch...</span>
            </>
          ) : (
            <>
              <CheckCircle className="w-3.5 h-3.5" />
              <span>Approve & Apply Patch ({fixData.remaining_attempts} Left)</span>
            </>
          )}
        </button>
      </div>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Root Cause Analysis */}
        <div className="p-5 rounded-xl bg-neutral-50/90 border border-black/15 text-xs font-mono space-y-3">
          <div className="flex items-center gap-2 text-[#D71920] font-bold uppercase tracking-wider text-[11px]">
            <AlertTriangle className="w-4 h-4" />
            <span>Root Cause Diagnosis</span>
          </div>
          <p className="text-neutral-700 leading-relaxed font-medium">{fixData.root_cause}</p>

          <div className="pt-3 border-t border-black/10 text-black">
            <span className="text-[#D71920] font-bold">CORRECTIVE ACTION: </span>
            <span className="text-neutral-800 font-medium">{fixData.suggested_fix}</span>
          </div>
        </div>

        {/* Diff Comparison */}
        <div>
          <div className="flex items-center justify-between text-xs font-mono text-neutral-600 mb-2 uppercase font-medium">
            <div className="flex items-center gap-2">
              <FileDiff className="w-4 h-4 text-black" />
              <span>Target File: {fixData.affected_file}</span>
            </div>
            <span className="text-neutral-400">.bak backup created</span>
          </div>

          <div className="rounded-xl border border-black/15 bg-neutral-950 p-4 text-xs font-mono overflow-x-auto leading-relaxed space-y-3 text-neutral-200 shadow-md">
            {fixData.original_snippet && (
              <div className="p-3 rounded bg-black border border-[#D71920]/40 text-[#D71920] whitespace-pre-wrap">
                <div className="text-[10px] uppercase font-bold text-neutral-400 mb-1">- PREVIOUS CODE:</div>
                {fixData.original_snippet}
              </div>
            )}

            {fixData.replacement_snippet && (
              <div className="p-3 rounded bg-black border border-white/20 text-white whitespace-pre-wrap">
                <div className="text-[10px] uppercase font-bold text-[#D71920] mb-1">+ SURGICAL CORRECTION:</div>
                {fixData.replacement_snippet}
              </div>
            )}

            {fixData.diff && (
              <pre className="text-neutral-400 text-[11px] pt-2 border-t border-white/10 whitespace-pre-wrap">
                {fixData.diff}
              </pre>
            )}
          </div>
        </div>

        {/* 3 Attempt Limit Notice */}
        <div className="text-[11px] font-mono text-neutral-500 flex items-center justify-between pt-2">
          <span>Enforcing maximum 3 AI auto-fix attempts per session.</span>
          <span className="text-[#D71920] font-bold tabular-nums">
            {fixData.remaining_attempts} ATTEMPTS REMAINING
          </span>
        </div>
      </div>
    </div>
  );
};
