import React, { useRef, useEffect, useState } from 'react';
import { Terminal, Copy, Check, ArrowDown, Square } from 'lucide-react';

interface LiveTerminalProps {
  logs: string[];
  status: 'pending' | 'building' | 'success' | 'failed' | 'cancelled';
  duration: number;
  stage: string;
  imageName: string;
  onCancel?: () => void;
}

export const LiveTerminal: React.FC<LiveTerminalProps> = ({
  logs,
  status,
  duration,
  stage,
  imageName,
  onCancel,
}) => {
  const terminalEndRef = useRef<HTMLDivElement>(null);
  const [autoScroll, setAutoScroll] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (autoScroll && terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs, autoScroll]);

  const handleCopy = () => {
    navigator.clipboard.writeText(logs.join('\n'));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getStatusColor = () => {
    switch (status) {
      case 'building':
        return 'text-white bg-neutral-900 border-[#D71920] shadow-[0_0_8px_rgba(215,25,32,0.3)]';
      case 'success':
        return 'text-emerald-400 bg-neutral-900 border-emerald-500/40';
      case 'failed':
        return 'text-[#D71920] bg-neutral-950 border-[#D71920] shadow-[0_0_10px_rgba(215,25,32,0.4)]';
      case 'cancelled':
        return 'text-amber-400 bg-neutral-900 border-amber-500/40';
      default:
        return 'text-neutral-500 bg-neutral-900 border-white/10';
    }
  };

  return (
    <div className="rounded-xl border border-white/15 bg-black overflow-hidden shadow-2xl">
      {/* Terminal Bar (Nothing Industrial Style) */}
      <div className="flex flex-wrap items-center justify-between border-b border-white/10 px-4 py-2.5 bg-neutral-950 gap-2">
        <div className="flex items-center gap-3">
          {/* Nothing Red glyph indicator */}
          <div className="flex items-center gap-2">
            <span className={`w-2.5 h-2.5 rounded-full ${status === 'building' ? 'bg-[#D71920] animate-pulse shadow-[0_0_8px_#D71920]' : 'bg-neutral-600'}`} />
          </div>

          <div className="flex items-center gap-2 text-xs font-mono text-neutral-300">
            <Terminal className="w-3.5 h-3.5 text-neutral-400" />
            <span className="font-bold text-white uppercase">{imageName || 'DOCKMIND-BUILD'}</span>
            <span className="text-neutral-600">/</span>
            <span className="text-neutral-400 truncate max-w-[200px]">{stage}</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Status Badge */}
          <span className={`px-2.5 py-0.5 rounded text-[10px] font-mono font-bold uppercase tracking-wider border ${getStatusColor()}`}>
            {status}
          </span>

          {/* Duration */}
          <span className="text-xs font-mono text-neutral-400 tabular-nums">
            {duration.toFixed(1)}s
          </span>

          {/* Cancel Button */}
          {status === 'building' && onCancel && (
            <button
              onClick={onCancel}
              className="flex items-center gap-1 px-2.5 py-1 text-xs font-mono font-bold text-white bg-neutral-900 hover:bg-[#D71920] border border-white/20 rounded-md transition-colors cursor-pointer"
            >
              <Square className="w-3 h-3 fill-current" />
              <span>STOP</span>
            </button>
          )}

          {/* Auto-scroll toggle */}
          <button
            onClick={() => setAutoScroll(!autoScroll)}
            className={`p-1 rounded text-xs transition-colors cursor-pointer ${
              autoScroll ? 'text-white bg-neutral-800' : 'text-neutral-600 hover:text-neutral-300'
            }`}
            title="Auto-scroll"
          >
            <ArrowDown className="w-3.5 h-3.5" />
          </button>

          {/* Copy logs */}
          <button
            onClick={handleCopy}
            className="p-1 text-neutral-400 hover:text-white rounded hover:bg-neutral-800 transition-colors cursor-pointer"
            title="Copy logs"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Terminal Log Output */}
      <div className="p-4 font-mono text-xs text-neutral-300 h-84 overflow-y-auto leading-relaxed select-text space-y-1 bg-black">
        {logs.length === 0 ? (
          <div className="text-neutral-600 italic font-mono">[DOCKMIND] Initializing build subprocess...</div>
        ) : (
          logs.map((line, idx) => {
            const isError = line.toLowerCase().includes('error:') || line.toLowerCase().includes('failed') || line.toLowerCase().includes('err!');
            const isWarning = line.toLowerCase().includes('warning') || line.toLowerCase().includes('warn');
            const isSuccess = line.toLowerCase().includes('success') || line.toLowerCase().includes('complete');
            const isStep = line.startsWith('Step ') || line.startsWith('-->') || line.startsWith('#');

            return (
              <div
                key={idx}
                className={`whitespace-pre-wrap font-mono ${
                  isError
                    ? 'text-[#D71920] font-bold bg-[#D71920]/10 px-1 rounded'
                    : isWarning
                    ? 'text-amber-300'
                    : isSuccess
                    ? 'text-emerald-400 font-bold'
                    : isStep
                    ? 'text-white font-semibold'
                    : 'text-neutral-300'
                }`}
              >
                {line}
              </div>
            );
          })
        )}
        <div ref={terminalEndRef} />
      </div>
    </div>
  );
};
