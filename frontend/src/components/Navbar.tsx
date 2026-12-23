import { LogOut, Activity, BookOpen, Github } from 'lucide-react';
import type { HealthStatus } from '../types';

interface Props {
  onSignOut?: () => void;
  health: HealthStatus | null;
  onOpenHealthModal: () => void;
  onOpenHelpModal: () => void;
}

export function Navbar({ onSignOut, health, onOpenHealthModal, onOpenHelpModal }: Props) {
  return (
    <header className="site-header">
      <div className="mx-auto flex h-full max-w-6xl items-center justify-between px-5 sm:px-8">
        <div className="wordmark">
          <svg aria-hidden="true" width="33" height="34" viewBox="0 0 34 36" fill="#d71920">
            <path d="M1 9 17 1l16 8-16 8z"/>
            <path d="M1 12l14.5 7.3V35L1 27.6z" fill="#a80e18"/>
            <path d="M18.5 19.3 33 12v15.6L18.5 35z"/>
            <path d="M23 20v9m5-11.5v9" stroke="white" strokeWidth="1.7"/>
          </svg>
          <span>DockerMind<span className="text-[#d71920]">.AI</span></span>
        </div>
        <nav className="nav-actions" aria-label="Resources">
          <button onClick={onOpenHelpModal} aria-label="Project guide"><BookOpen size={17}/><span className="hidden sm:inline">Guide</span></button>
          <button onClick={onOpenHealthModal} aria-label="Service status" title="Service status">
            <Activity size={18} className={health ? '' : 'text-[#d71920]'}/>
          </button>
          <a href="https://github.com/praveen-1207/DockerMind.Ai" target="_blank" rel="noreferrer" aria-label="View DockerMind on GitHub" title="View on GitHub"><Github size={19}/></a>
          {onSignOut && <button onClick={onSignOut} aria-label="Sign out" title="Sign out"><LogOut size={17}/></button>}
        </nav>
      </div>
    </header>
  );
}
