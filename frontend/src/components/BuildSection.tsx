import React, { useState } from 'react';
import { Play, RotateCcw, AlertTriangle, ArrowRight, ArrowLeft, Wrench, FileCheck } from 'lucide-react';
import { BuildStatusResponse } from '../types';
import { LiveTerminal } from './LiveTerminal';

interface BuildSectionProps {
  status: BuildStatusResponse | null;
  onStartBuild: (imageTag: string, simulateFailure: boolean) => void;
  onCancelBuild: () => void;
  onProceedToFix: () => void;
  onProceedToReport: () => void;
  onBack: () => void;
  isBuilding: boolean;
}

export const BuildSection: React.FC<BuildSectionProps> = ({
  status,
  onStartBuild,
  onCancelBuild,
  onProceedToFix,
  onProceedToReport,
  onBack,
  isBuilding,
}) => {
  const [imageTag, setImageTag] = useState(status?.image_name || 'dockmind-project:latest');
  const [simulateFailure, setSimulateFailure] = useState(false);

  const handleStart = () => {
    onStartBuild(imageTag, simulateFailure);
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      {/* Stage Header */}
      <div className="flex items-center justify-between mb-6">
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
              [STAGE 06] // BUILD & RUNTIME ENGINE
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>Container Build Process</span>
              {status?.status === 'building' && (
                <span className="w-2.5 h-2.5 rounded-full bg-[#D71920] animate-pulse shadow-[0_0_8px_rgba(215,25,32,0.6)]" />
              )}
            </h2>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2.5">
          {!isBuilding && status?.status === 'failed' && (
            <button
              onClick={onProceedToFix}
              className="px-5 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.35)] transition-all cursor-pointer animate-pulse"
            >
              <Wrench className="w-3.5 h-3.5" />
              <span>Diagnose Error with AI</span>
            </button>
          )}

          {!isBuilding && status?.status === 'success' && (
            <button
              onClick={onProceedToReport}
              className="px-6 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-md transition-all cursor-pointer"
            >
              <FileCheck className="w-3.5 h-3.5 text-[#D71920]" />
              <span>View Final Report</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          )}

          <button
            onClick={handleStart}
            disabled={isBuilding}
            className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] disabled:opacity-50 text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
          >
            {isBuilding ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                <span>Building Image...</span>
              </>
            ) : (
              <>
                <Play className="w-3.5 h-3.5 fill-current" />
                <span>{status ? 'Rebuild Image' : 'Start Docker Build'}</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-5">
        {/* Tag & Simulator Strip */}
        <div className="flex flex-wrap items-center justify-between gap-4 bg-neutral-100/90 p-3.5 rounded-xl border border-black/10 text-xs font-mono">
          <div className="flex items-center gap-2">
            <span className="text-neutral-600 uppercase font-bold">Image Tag:</span>
            <input
              type="text"
              value={imageTag}
              onChange={(e) => setImageTag(e.target.value)}
              disabled={isBuilding}
              className="bg-white border border-black/15 rounded-lg px-3 py-1.5 text-black font-mono text-xs focus:outline-none focus:border-[#D71920] w-56 shadow-2xs font-medium"
            />
          </div>

          <label className="flex items-center gap-2 text-neutral-600 hover:text-black cursor-pointer select-none">
            <input
              type="checkbox"
              checked={simulateFailure}
              onChange={(e) => setSimulateFailure(e.target.checked)}
              disabled={isBuilding}
              className="rounded border-black/20 text-[#D71920] focus:ring-[#D71920] bg-white w-3.5 h-3.5"
            />
            <span className="text-neutral-700 flex items-center gap-1.5 uppercase text-[11px] font-bold">
              <AlertTriangle className="w-3.5 h-3.5 text-[#D71920]" />
              <span>Simulate compilation failure (tests AI auto-fix)</span>
            </span>
          </label>
        </div>

        {/* Live Terminal Component */}
        <LiveTerminal
          logs={status?.log_lines || []}
          status={status?.status || 'pending'}
          duration={status?.duration_seconds || 0}
          stage={status?.current_stage || 'READY TO BUILD'}
          imageName={status?.image_name || imageTag}
          onCancel={onCancelBuild}
        />
      </div>
    </div>
  );
};
