import React, { useState } from 'react';
import { X, Copy, Check, Terminal, Shield, Cpu, Zap } from 'lucide-react';

interface GuideModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const GuideModal: React.FC<GuideModalProps> = ({ isOpen, onClose }) => {
  const [copied, setCopied] = useState<string | null>(null);
  if (!isOpen) return null;

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const psCode = `py -3.12 -m venv .venv\n.venv\\Scripts\\activate\npip install -r backend/requirements.txt\nollama pull qwen2.5-coder:1.5b\nnpm --prefix frontend ci\nnpm run dev`;

  return (
    <div role="dialog" aria-modal="true" aria-label="Setup guide" className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-md animate-fade-in">
      <div className="relative w-full max-w-2xl bg-white border border-black/15 rounded-2xl shadow-2xl p-6 sm:p-8 text-neutral-900 max-h-[90vh] overflow-y-auto font-mono">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-black/10">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#D71920]" />
            <h3 className="text-sm font-bold uppercase tracking-wider text-black">
              DockMind AI // System Specification
            </h3>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-neutral-500 hover:text-black hover:bg-neutral-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content */}
        <div className="space-y-5 my-6 text-xs text-neutral-700 leading-relaxed font-medium">
          <div>
            <div className="text-black font-bold uppercase mb-1">// Zero-Cost Guarantee</div>
            <p className="text-neutral-600">
              Operates 100% free of paid API keys. AI processing runs on your local CPU via Ollama with Qwen2.5-Coder 1.5B.
            </p>
          </div>

          <div>
            <div className="text-black font-bold uppercase mb-1">// Strict Python 3.12 Standard</div>
            <p className="text-neutral-600">
              Standardized on Python 3.12. Do NOT use Python 3.13 or 3.14 to prevent library breakage.
            </p>
          </div>

          <div>
            <div className="flex items-center justify-between text-black font-bold uppercase mb-1.5">
              <span>// Quick Start (PowerShell):</span>
              <button
                onClick={() => copyToClipboard(psCode, 'ps')}
                className="text-[#D71920] hover:text-[#b8141a] flex items-center gap-1 cursor-pointer font-bold"
              >
                {copied === 'ps' ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied === 'ps' ? 'COPIED' : 'COPY'}</span>
              </button>
            </div>
            <pre className="p-3.5 bg-neutral-100 rounded-xl border border-black/10 text-neutral-800 text-[11px] overflow-x-auto font-bold">
              {psCode}
            </pre>
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            onClick={onClose}
            className="px-5 py-2 text-xs font-bold uppercase tracking-wider text-white bg-black hover:bg-neutral-800 rounded-xl transition-colors cursor-pointer"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
