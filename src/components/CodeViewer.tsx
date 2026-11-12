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

  const activeTab = externalActiveTab || internalTab;
  const currentFile = files.find((f) => f.name === activeTab) || files[0];

  const handleTabClick = (tabName: string) => {
    setInternalTab(tabName);
    onTabChange?.(tabName);
  };

  const handleCopy = () => {
    if (!currentFile) return;
    navigator.clipboard.writeText(currentFile.content);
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
    <div className="rounded-xl border border-white/10 bg-black overflow-hidden shadow-2xl">
      {/* Tab bar header */}
      <div className="flex items-center justify-between border-b border-white/10 px-3 py-2 bg-neutral-950">
        <div className="flex items-center gap-1.5 overflow-x-auto">
          {files.map((file) => (
            <button
              key={file.name}
              type="button"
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
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="flex items-center gap-1.5 px-3 py-1 text-xs font-mono font-medium text-neutral-300 hover:text-white bg-neutral-900 hover:bg-neutral-800 border border-white/10 rounded-md transition-colors cursor-pointer"
            title="Copy code"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'COPIED' : 'COPY'}</span>
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="flex items-center gap-1.5 px-3 py-1 text-xs font-mono font-medium text-neutral-300 hover:text-white bg-neutral-900 hover:bg-neutral-800 border border-white/10 rounded-md transition-colors cursor-pointer"
            title="Download file"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">SAVE</span>
          </button>
        </div>
      </div>

      {/* Code body with line numbers */}
      <div className="p-4 overflow-x-auto max-h-[460px] text-xs font-mono leading-relaxed select-text">
        <table className="w-full border-collapse">
          <tbody>
            {lines.map((line, idx) => {
              const firstWord = line.trim().split(' ')[0];
              const isDockerKeyword = ['FROM', 'RUN', 'COPY', 'CMD', 'EXPOSE', 'ENV', 'WORKDIR', 'USER', 'ARG', 'ENTRYPOINT'].includes(firstWord);

              return (
                <tr key={idx} className="hover:bg-neutral-900/40 transition-colors">
                  <td className="text-right pr-4 text-neutral-600 select-none w-8 align-top tabular-nums font-mono text-[11px]">
                    {idx + 1}
                  </td>
                  <td className="text-neutral-200 whitespace-pre font-mono">
                    {line.startsWith('#') ? (
                      <span className="text-neutral-500 italic">{line}</span>
                    ) : isDockerKeyword ? (
                      <span>
                        <span className="text-[#D71920] font-bold">{firstWord} </span>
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
