import React from 'react';
import { Box, Activity, Github, Cpu, HelpCircle } from 'lucide-react';
import { HealthStatus } from '../types';

interface NavbarProps {
  health: HealthStatus | null;
  onOpenHealthModal: () => void;
  onOpenHelpModal: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  health,
  onOpenHealthModal,
  onOpenHelpModal,
}) => {
  return (
    <header className="sticky top-0 z-50 bg-white/80 backdrop-blur-xl border-b border-black/10 px-3 sm:px-6 py-3.5 transition-all">
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-2 lg:gap-8">
        {/* Zone 1: Brand Wordmark (Nothing Phone White Edition) */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neutral-100 border border-black/15 flex items-center justify-center relative overflow-hidden shadow-xs">
            <div className="w-2.5 h-2.5 rounded-full bg-[#D71920] shadow-[0_0_8px_rgba(215,25,32,0.6)]" />
          </div>
          <div className="flex items-baseline gap-1.5">
            <span className="text-base font-mono font-black tracking-widest text-black uppercase">
              DockMind
            </span>
            <span className="text-xs font-mono text-[#D71920] font-bold tracking-wider">
              (AI)
            </span>
          </div>
        </div>

        {/* Zone 2: Navigation Links (Pure monochrome typography) */}
        <nav className="hidden lg:flex items-center gap-8 text-xs font-mono text-neutral-500 uppercase tracking-wider">
          <span className="text-neutral-400">{health ? 'API ONLINE' : 'API UNCONFIRMED'}</span>
          <span className="text-neutral-300">/</span>
          <button
            onClick={onOpenHelpModal}
            className="hover:text-black transition-colors cursor-pointer flex items-center gap-1.5 font-medium"
          >
            <HelpCircle className="w-3.5 h-3.5 text-neutral-500" />
            <span>Guide & Spec</span>
          </button>
        </nav>

        {/* Zone 3: Engine Diagnostics & Action */}
        <div className="flex items-center gap-3 shrink-0">
          <button
            onClick={onOpenHealthModal}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-mono bg-neutral-100 hover:bg-neutral-200/80 border border-black/10 text-neutral-800 transition-all cursor-pointer group shadow-2xs"
            title="Inspect Python 3.12 and AI Engine Status"
          >
            <span className="w-1.5 h-1.5 rounded-full bg-[#D71920] animate-pulse" />
            <span className="hidden sm:inline text-black font-bold">PY 3.12</span>
            <span className="hidden sm:inline text-neutral-400">·</span>
            <span className="text-neutral-600 group-hover:text-black font-medium">
              {health?.ai_provider === 'groq' && !health.ai_error ? 'Groq' : 'Static'}
            </span>
          </button>

          <button aria-label="Setup guide" onClick={onOpenHelpModal} className="lg:hidden">
            <HelpCircle className="w-4 h-4" />
          </button>
          <a
            href="https://github.com/praveen-1207/DockerMind.Ai"
            target="_blank"
            rel="noreferrer"
            className="hidden sm:block p-2 rounded-lg text-neutral-500 hover:text-black hover:bg-neutral-100 border border-transparent hover:border-black/10 transition-colors"
            title="GitHub"
          >
            <Github className="w-4 h-4" />
          </a>
        </div>
      </div>
    </header>
  );
};
