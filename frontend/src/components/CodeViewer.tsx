import React, { useState } from 'react';
import { Copy, Check, Download, FileCode } from 'lucide-react';

interface CodeViewerProps {
  files: {
    name: string;
    content: string;
    language: string;
  }[];
  activeTab?: string;
  onTabChange?: (tab: string) => void;
}

export const CodeViewer: React.FC<CodeViewerProps> = ({
  files,
  activeTab: externalActiveTab,
  onTabChange,
}) => {
  const [internalTab, setInternalTab] = useState(files[0]?.name || 'Dockerfile');
  const [copied, setCopied] = useState(false);

  const selected = externalActiveTab || internalTab;
  const activeTab = files.some(file => file.name === selected) ? selected : files[0].name;
  const currentFile = files.find((f) => f.name === activeTab) || files[0];

  const handleTabClick = (tabName: string) => {
    setCopyError(false);
    setCopied(false);
    setInternalTab(tabName);
    onTabChange?.(tabName);
  };

  const [copyError, setCopyError] = useState(false);
  const handleCopy = async () => {
    if (!currentFile) return;
    try {
      await navigator.clipboard.writeText(currentFile.content);
      setCopyError(false);
    } catch {
      setCopyError(true);
      return;
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    if (!currentFile) return;
    const blob = new Blob([currentFile.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = currentFile.name;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  if (!currentFile) return null;

  const lines = currentFile.content.split('\n');

  return (
    <div className="rounded-xl border border-white/10 bg-[#151518] overflow-hidden">
      {/* Tab bar header */}
      <div className="flex flex-wrap sm:flex-nowrap items-center gap-2 justify-between border-b border-white/10 px-3 py-2 bg-neutral-950">
        <select aria-label="Preview file" className="sm:hidden min-w-0 flex-1 rounded-lg border border-white/20 bg-neutral-900 p-2 text-sm text-white"
          value={activeTab} onChange={e => handleTabClick(e.target.value)}>
          {files.map(file => <option key={file.name}>{file.name}</option>)}
        </select>
        <div className="hidden sm:flex min-w-0 items-center gap-1.5 overflow-x-auto">
          {files.map((file) => (
            <button
              key={file.name}
              type="button"
              aria-pressed={activeTab === file.name}
              onClick={() => handleTabClick(file.name)}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-mono transition-all whitespace-nowrap cursor-pointer uppercase ${
                activeTab === file.name
                  ? 'bg-neutral-900 text-white font-bold border border-[#D71920]/60 shadow-[0_0_8px_rgba(215,25,32,0.2)]'
                  : 'text-neutral-400 hover:text-white hover:bg-neutral-900/50'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${activeTab === file.name ? 'bg-[#D71920]' : 'bg-neutral-600'}`} />
              <span>{file.name}</span>
            </button>
          ))}
        </div>

        {/* Copy and Download Actions */}
        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="flex items-center gap-1.5 p-2 sm:px-3 text-xs font-mono font-medium text-neutral-300 hover:text-white bg-neutral-900 hover:bg-neutral-800 border border-white/10 rounded-md transition-colors cursor-pointer"
            title="Copy code"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span className="hidden sm:inline">{copied ? 'Copied' : 'Copy'}</span>
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="flex items-center gap-1.5 p-2 sm:px-3 text-xs font-mono font-medium text-neutral-300 hover:text-white bg-neutral-900 hover:bg-neutral-800 border border-white/10 rounded-md transition-colors cursor-pointer"
            title="Download file"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Save</span>
          </button>
        </div>
      </div>

      {copyError && <p role="alert" className="p-3 text-sm text-red-200">Clipboard unavailable. Select the code to copy it manually.</p>}
      <div className="p-4 overflow-x-auto max-h-[460px] text-xs font-mono leading-relaxed select-text">
        <table className="w-full border-collapse">
          <tbody>
            {lines.map((line, idx) => {
              const firstWord = line.trim().split(' ')[0];
              const isDockerKeyword = ['FROM', 'RUN', 'COPY', 'CMD', 'EXPOSE', 'ENV', 'WORKDIR', 'USER', 'ARG', 'ENTRYPOINT'].includes(firstWord);

              return (
                <tr key={idx} className="hover:bg-neutral-900/40 transition-colors">
                  <td className="whitespace-nowrap text-right pr-4 text-neutral-400 select-none w-8 align-top tabular-nums font-mono text-[11px]">
                    {idx + 1}
                  </td>
                  <td className="text-neutral-200 whitespace-pre font-mono">
                    {line.startsWith('#') ? (
                      <span className="text-neutral-400 italic">{line}</span>
                    ) : isDockerKeyword ? (
                      <span>
                        <span className="text-[#ff797d] font-bold">{firstWord} </span>
                        <span className="text-white">{line.slice(line.indexOf(firstWord) + firstWord.length + 1)}</span>
                      </span>
                    ) : (
                      line
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
