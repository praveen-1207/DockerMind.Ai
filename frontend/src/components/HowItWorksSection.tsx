import React, { useState } from 'react';
import { Terminal, Shield, Cpu, Zap, Copy, Check } from 'lucide-react';

export const HowItWorksSection: React.FC = () => {
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedCmd(id);
    setTimeout(() => setCopiedCmd(null), 2000);
  };

  const psCode = `# 1. Verify Python 3.12 is installed (do NOT use Python 3.13 or 3.14)
py -3.12 --version

# 2. Create isolated virtual environment using Python 3.12
py -3.12 -m venv .venv
.venv\\Scripts\\activate

# 3. Install tested compatible dependencies
pip install -r backend/requirements.txt

# 4. Pull lightweight local Ollama model (CPU-optimized for Intel i5)
ollama pull qwen2.5-coder:1.5b
# Run ollama serve separately if needed
npm --prefix frontend ci

# 5. Launch DockMind AI full-stack application
npm run dev`;

  const bashCode = `# 1. Verify Python 3.12
python3.12 --version

# 2. Create Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# 3. Install pinned dependencies
pip install -r backend/requirements.txt

# 4. Start local Ollama model
ollama pull qwen2.5-coder:1.5b
# Run ollama serve separately if needed
npm --prefix frontend ci

# 5. Launch DockMind AI server
npm run dev`;

  return (
    <section id="how-it-works" className="py-12 border-b border-slate-800/80">
      <div className="max-w-4xl mx-auto px-4">
        <div className="text-center mb-8">
          <div className="text-xs font-mono uppercase tracking-wider text-blue-400 mb-2">
            Architecture & Philosophy
          </div>
          <h2 className="text-3xl font-bold text-white">Zero-Cost. Local Execution. Real Docker.</h2>
          <p className="text-sm text-slate-400 max-w-xl mx-auto mt-2 text-balance">
            Designed specifically for local hardware with zero paid API keys, zero cloud databases, and zero tracking.
          </p>
        </div>

        {/* 3 Core Architectural Pillars */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <div className="p-5 rounded-2xl bg-[#111B2E] border border-slate-800">
            <div className="w-8 h-8 rounded-lg bg-blue-600/20 text-blue-400 flex items-center justify-center mb-3 border border-blue-500/20">
              <Cpu className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-semibold text-white mb-1.5">CPU-First Local AI</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Powered by Ollama with Qwen2.5-Coder 1.5B running on local Intel CPU threads without requiring NVIDIA GPUs or cloud credits.
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-[#111B2E] border border-slate-800">
            <div className="w-8 h-8 rounded-lg bg-emerald-600/20 text-emerald-400 flex items-center justify-center mb-3 border border-emerald-500/20">
              <Zap className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-semibold text-white mb-1.5">Python 3.12 Standard</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Strictly standardized on Python 3.12 with pinned versions for FastAPI, Pydantic v2, and Uvicorn to avoid package breakage.
            </p>
          </div>

          <div className="p-5 rounded-2xl bg-[#111B2E] border border-slate-800">
            <div className="w-8 h-8 rounded-lg bg-purple-600/20 text-purple-400 flex items-center justify-center mb-3 border border-purple-500/20">
              <Shield className="w-4 h-4" />
            </div>
            <h3 className="text-sm font-semibold text-white mb-1.5">Security & Isolation</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Built-in SSRF defense, Zip Slip path traversal blocking, 50MB archive limits, and automatic workspace cleanup.
            </p>
          </div>
        </div>

        {/* Setup Guide Terminal Tabs */}
        <div id="setup-guide" className="bg-[#111B2E] border border-slate-800 rounded-2xl p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800 mb-4">
            <div className="flex items-center gap-2">
              <Terminal className="w-4 h-4 text-blue-400" />
              <h3 className="text-sm font-semibold text-white">Local Development Setup Commands</h3>
            </div>
            <div className="text-xs text-slate-500 font-mono">
              Tested on ASUS VivoBook 15 · Intel i5 · 8GB RAM
            </div>
          </div>

          <div className="space-y-4">
            {/* Windows PowerShell snippet */}
            <div>
              <div className="flex items-center justify-between text-xs text-slate-300 font-medium mb-1.5">
                <span>Windows (PowerShell):</span>
                <button
                  onClick={() => handleCopy(psCode, 'ps')}
                  className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 cursor-pointer"
                >
                  {copiedCmd === 'ps' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copiedCmd === 'ps' ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
              <pre className="p-3.5 rounded-xl bg-[#080D1B] border border-slate-800 text-xs font-mono text-slate-300 overflow-x-auto leading-relaxed">
                {psCode}
              </pre>
            </div>

            {/* Linux / macOS snippet */}
            <div>
              <div className="flex items-center justify-between text-xs text-slate-300 font-medium mb-1.5">
                <span>Linux / macOS (Bash):</span>
                <button
                  onClick={() => handleCopy(bashCode, 'bash')}
                  className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 cursor-pointer"
                >
                  {copiedCmd === 'bash' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copiedCmd === 'bash' ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
              <pre className="p-3.5 rounded-xl bg-[#080D1B] border border-slate-800 text-xs font-mono text-slate-300 overflow-x-auto leading-relaxed">
                {bashCode}
              </pre>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
