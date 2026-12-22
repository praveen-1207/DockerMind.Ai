import React from 'react';
import { X, CheckCircle2, AlertCircle, Cpu, Server, Terminal, HardDrive, RefreshCw } from 'lucide-react';
import { HealthStatus } from '../types';

interface EngineStatusModalProps {
  isOpen: boolean;
  onClose: () => void;
  health: HealthStatus | null;
  onRefresh: () => void;
  loading: boolean;
}

export const EngineStatusModal: React.FC<EngineStatusModalProps> = ({
  isOpen,
  onClose,
  health,
  onRefresh,
  loading,
}) => {
  if (!isOpen) return null;

  return (
    <div role="dialog" aria-modal="true" aria-label="Engine status" className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-md animate-fade-in">
      <div className="relative w-full max-w-2xl bg-white border border-black/15 rounded-2xl shadow-2xl p-6 sm:p-8 text-neutral-900 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-black/10">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-neutral-100 border border-black/10 flex items-center justify-center">
              <span className="w-2.5 h-2.5 rounded-full bg-[#D71920]" />
            </div>
            <div>
              <h3 className="text-sm font-mono font-bold uppercase tracking-wider text-black">
                Engine Diagnostics // Local Hardware
              </h3>
              <p className="text-xs font-mono text-neutral-500">
                Zero-cost runtime verified for Intel i5 / 8GB RAM profile
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={onRefresh}
              disabled={loading}
              className="p-1.5 rounded-lg text-neutral-500 hover:text-black hover:bg-neutral-100 transition-colors"
              title="Refresh"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-neutral-500 hover:text-black hover:bg-neutral-100 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Diagnostic Status Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5 my-6 font-mono">
          {/* Python 3.12 Check */}
          <div className="p-4 rounded-xl bg-neutral-50/80 border border-black/10 flex items-start gap-3">
            <div className={`mt-0.5 ${health?.python_compatible ? 'text-emerald-500' : 'text-[#D71920]'}`}>
              {health?.python_compatible ? <CheckCircle2 className="w-4 h-4 text-emerald-500" /> : <AlertCircle className="w-4 h-4" />}
            </div>
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-neutral-500">Backend Runtime</div>
              <div className="text-sm font-bold text-black mt-0.5">
                Python {health?.python_version || '3.12'}
              </div>
              <div className="text-[11px] text-neutral-600 mt-1 font-medium">
                {health?.python_compatible
                  ? 'Python 3.12 active in virtual environment.'
                  : 'Notice: Python 3.12 is required.'}
              </div>
            </div>
          </div>

          {/* Local Ollama Check */}
          <div className="p-4 rounded-xl bg-neutral-50/80 border border-black/10 flex items-start gap-3">
            <div className="mt-0.5 text-[#D71920]">
              <Server className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-neutral-500">Local AI Inference</div>
              <div className="text-sm font-bold text-black mt-0.5">
                Ollama · {health?.ollama_model || 'qwen2.5-coder:1.5b'}
              </div>
              <div className="text-[11px] text-neutral-600 mt-1 font-medium">
                {health?.ollama_running
                  ? health.ollama_model_available ? 'Model available locally.' : 'Model missing. Static analysis available.'
                  : 'Dual Engine: Using static rules fallback. Run "ollama serve".'}
              </div>
            </div>
          </div>

          {/* Docker Engine Check */}
          <div className="p-4 rounded-xl bg-neutral-50/80 border border-black/10 flex items-start gap-3">
            <div className="mt-0.5 text-neutral-600">
              <Terminal className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-neutral-500">Container Runtime</div>
              <div className="text-sm font-bold text-black mt-0.5">
                {health?.docker_running ? 'Docker Engine Online' : 'Docker Standby'}
              </div>
              <div className="text-[11px] text-neutral-600 mt-1 font-medium">
                {health?.docker_running
                  ? 'Engine detected. Execution remains disabled.'
                  : 'Docker offline. Static analysis available.'}
              </div>
            </div>
          </div>

          {/* Hardware Allocation */}
          <div className="p-4 rounded-xl bg-neutral-50/80 border border-black/10 flex items-start gap-3">
            <div className="mt-0.5 text-neutral-600">
              <HardDrive className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-neutral-500">System Memory</div>
              <div className="text-sm font-bold text-black mt-0.5 tabular-nums">
                {health?.free_memory_mb ? `${Math.round(health.free_memory_mb)} MB Free` : 'Unavailable'}
              </div>
              <div className="text-[11px] text-neutral-600 mt-1 font-medium">
                Thread throttle active for CPU stability.
              </div>
            </div>
          </div>
        </div>

        {/* Setup Commands */}
        <div className="p-4 rounded-xl bg-neutral-100 border border-black/10 text-xs font-mono space-y-2">
          <div className="font-bold text-black uppercase text-[11px]">// Windows PowerShell Setup:</div>
          <div className="text-neutral-700 space-y-1 font-medium">
            <div className="text-black">ollama pull qwen2.5-coder:1.5b</div>
            <div className="text-black">ollama serve</div>
            <div className="text-[#D71920] font-bold">py -3.12 -m venv .venv; .venv\Scripts\activate</div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-6 flex justify-end">
          <button
            onClick={onClose}
            className="px-5 py-2 text-xs font-mono font-bold uppercase tracking-wider text-white bg-[#D71920] hover:bg-[#b8141a] rounded-xl transition-colors cursor-pointer shadow-xs"
          >
            Close Diagnostics
          </button>
        </div>
      </div>
    </div>
  );
};
