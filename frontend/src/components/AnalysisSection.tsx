import React, { useState } from 'react';
import {
  Code,
  Package,
  Server,
  FolderTree,
  Folder,
  File,
  ChevronRight,
  ChevronDown,
  Edit2,
  Check,
  ArrowRight,
  ArrowLeft,
} from 'lucide-react';
import { ProjectAnalysisResponse, FileTreeNode } from '../types';

import { requestAdvice } from '../services/api';

interface AnalysisSectionProps {
  data: ProjectAnalysisResponse | null;
  onProceedToConfig: (overrides: { port?: number; startupCommand?: string }) => void;
  onBack: () => void;
  loading: boolean;
}

const TreeNode: React.FC<{ node: FileTreeNode; level?: number }> = ({ node, level = 0 }) => {
  const [isOpen, setIsOpen] = useState(level < 1);

  if (node.is_dir) {
    return (
      <div className="font-mono text-xs">
        <div
          onClick={() => setIsOpen(!isOpen)}
          className="flex items-center gap-1.5 py-1 px-1.5 hover:bg-neutral-100 rounded cursor-pointer text-neutral-700 hover:text-black"
          style={{ paddingLeft: `${level * 14 + 6}px` }}
        >
          {isOpen ? <ChevronDown className="w-3.5 h-3.5 text-[#D71920]" /> : <ChevronRight className="w-3.5 h-3.5 text-neutral-400" />}
          <Folder className="w-3.5 h-3.5 text-neutral-800" />
          <span className="font-medium">{node.name}</span>
        </div>
        {isOpen && node.children && (
          <div>
            {node.children.map((child) => (
              <TreeNode key={child.path} node={child} level={level + 1} />
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      className="flex items-center gap-1.5 py-1 px-1.5 hover:bg-neutral-100/70 rounded text-xs font-mono text-neutral-600"
      style={{ paddingLeft: `${level * 14 + 20}px` }}
    >
      <File className="w-3.5 h-3.5 text-neutral-400" />
      <span>{node.name}</span>
      {node.size !== undefined && (
        <span className="text-[10px] text-neutral-400 tabular-nums ml-auto font-mono">
          {node.size > 1024 ? `${(node.size / 1024).toFixed(1)} KB` : `${node.size} B`}
        </span>
      )}
    </div>
  );
};

export const AnalysisSection: React.FC<AnalysisSectionProps> = ({
  data,
  onProceedToConfig,
  onBack,
  loading,
}) => {
  const [customPort, setCustomPort] = useState(data?.port ?? 8000);
  const [customStartupCmd, setCustomStartupCmd] = useState(data?.startup_command ?? '');
  const [isEditing, setIsEditing] = useState(false);
  const [depSearch, setDepSearch] = useState('');
  const [advice, setAdvice] = useState('');
  const [pending, setPending] = useState(false);
  if (!data) return null;

  const filteredDeps = data.dependencies.filter((d) =>
    d.name.toLowerCase().includes(depSearch.toLowerCase())
  );

  const handleGenerate = () => {
    onProceedToConfig({
      port: customPort,
      startupCommand: customStartupCmd,
    });
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      {!data.private_snapshot && (
        <div className="mb-5 rounded-xl border border-black/10 p-4 text-sm">
          <button disabled={pending} className="font-bold underline cursor-pointer" onClick={async () => {
            setPending(true);
            setAdvice('');
            try {
              setAdvice(await requestAdvice(data.session_id));
            } catch (error) {
              setAdvice(error instanceof Error ? error.message : 'AI unavailable');
            } finally {
              setPending(false);
            }
          }}>{pending ? 'Requesting tips...' : 'Get AI Docker security tips'}</button>
          <p className="text-xs text-neutral-600">Only the language category may go to the configured AI provider. Verify suggestions before use.</p>
          <p role="status" className="whitespace-pre-wrap break-words">{advice}</p>
        </div>
      )}
      {/* Stage Header */}
      <div className="flex flex-wrap gap-3 items-center justify-between mb-6">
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
              [STAGE 03] // STACK ARCHITECTURE
            </div>
            <h2 className="text-xl font-bold font-mono text-black flex items-center gap-2">
              <span>{data.project_name}</span>
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-neutral-100 text-[#D71920] border border-black/10 font-bold">
                {data.framework}
              </span>
            </h2>
          </div>
        </div>

        <button
          onClick={handleGenerate}
          disabled={loading || customPort < 1 || customPort > 65535 || !customStartupCmd.trim()}
          className="px-6 py-2.5 rounded-xl bg-[#D71920] hover:bg-[#b8141a] text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer"
        >
          {loading ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              <span>Generating Config...</span>
            </>
          ) : (
            <>
              <span>Generate Docker Configuration</span>
              <ArrowRight className="w-4 h-4" />
            </>
          )}
        </button>
      </div>

      {/* Main Glass Card */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 space-y-6">
        {/* Metric Tiles */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Language</div>
            <div className="text-base font-bold text-black font-mono mt-1">{data.language}</div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Package Manager</div>
            <div className="text-base font-bold text-black font-mono mt-1">{data.package_manager}</div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Entry Point</div>
            <div className="text-base font-bold text-black font-mono mt-1 truncate" title={data.entry_point}>
              {data.entry_point || 'None'}
            </div>
          </div>

          <div className="p-4 bg-neutral-50/80 rounded-xl border border-black/10">
            <div className="text-[10px] font-mono font-bold text-neutral-500 uppercase">Target Port</div>
            <div className="text-base font-bold text-[#D71920] font-mono mt-1 tabular-nums">
              {customPort}
            </div>
          </div>
        </div>

        {/* Runtime Parameters (Customizable) */}
        <div className="bg-neutral-50/80 rounded-xl p-5 border border-black/10">
          <div className="flex items-center justify-between mb-3">
            <div className="text-xs font-mono font-bold uppercase tracking-wider text-black flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-[#D71920]" />
              <span>Runtime Execution Parameters</span>
            </div>
            <button
              type="button"
              hidden={data.private_snapshot}
              onClick={() => setIsEditing(!isEditing)}
              className="text-xs font-mono font-bold text-[#D71920] hover:text-black flex items-center gap-1 cursor-pointer transition-colors"
            >
              {isEditing ? <Check className="w-3.5 h-3.5" /> : <Edit2 className="w-3.5 h-3.5" />}
              <span>{isEditing ? 'DONE EDITING' : 'CUSTOMIZE'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
            <div>
              <label className="text-neutral-500 block mb-1 uppercase text-[10px] font-bold">Container Startup Command</label>
              {isEditing ? (
                <input
                  type="text"
                  value={customStartupCmd}
                  onChange={(e) => setCustomStartupCmd(e.target.value)}
                  className="w-full bg-white border border-[#D71920]/60 rounded-lg px-3 py-2 text-black focus:outline-none shadow-2xs"
                />
              ) : (
                <div className="bg-white rounded-lg px-3 py-2 text-neutral-900 border border-black/10 truncate font-medium">
                  {customStartupCmd}
                </div>
              )}
            </div>

            <div>
              <label className="text-neutral-500 block mb-1 uppercase text-[10px] font-bold">Application Port</label>
              {isEditing ? (
                <input
                  type="number"
                  min={1} max={65535} aria-label="Application port"
                  value={customPort}
                  onChange={(e) => setCustomPort(parseInt(e.target.value, 10) || 8000)}
                  className="w-full bg-white border border-[#D71920]/60 rounded-lg px-3 py-2 text-black focus:outline-none shadow-2xs"
                />
              ) : (
                <div className="bg-white rounded-lg px-3 py-2 text-[#D71920] font-bold border border-black/10 tabular-nums">
                  {customPort}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Two-Column Detail: File Tree & Dependencies */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Project Tree */}
          <div className="bg-neutral-50/80 rounded-xl p-4 border border-black/10">
            <div className="flex items-center gap-2 text-xs font-mono font-bold text-black mb-3 uppercase tracking-wider">
              <FolderTree className="w-4 h-4 text-neutral-600" />
              <span>Repository Structure</span>
            </div>
            <div className="max-h-56 overflow-y-auto pr-1">
              {data.structure_tree.length > 0 ? (
                data.structure_tree.map((node) => <TreeNode key={node.path} node={node} />)
              ) : (
                <div className="text-xs font-mono text-neutral-400 italic">{data.private_snapshot ? 'Private file names withheld' : 'No files available'}</div>
              )}
            </div>
          </div>

          {/* Dependencies List */}
          <div className="bg-neutral-50/80 rounded-xl p-4 border border-black/10">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-black uppercase tracking-wider">
                <Package className="w-4 h-4 text-neutral-600" />
                <span>Dependencies ({data.dependencies.length})</span>
              </div>
              {data.dependencies.length > 5 && (
                <input
                  type="text"
                  placeholder="FILTER..."
                  value={depSearch}
                  onChange={(e) => setDepSearch(e.target.value)}
                  className="bg-white border border-black/15 rounded px-2 py-0.5 text-[10px] font-mono text-black focus:outline-none w-24"
                />
              )}
            </div>
            <div className="max-h-56 overflow-y-auto pr-1 space-y-1">
              {filteredDeps.length > 0 ? (
                filteredDeps.map((dep, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between text-xs font-mono py-1 px-2.5 rounded bg-white border border-black/5"
                  >
                    <span className="text-neutral-800 font-medium truncate max-w-[160px]">{dep.name}</span>
                    <span className="text-[11px] text-neutral-500 font-mono">{dep.version || 'latest'}</span>
                  </div>
                ))
              ) : (
                <div className="text-xs font-mono text-neutral-400 italic py-2">
                  {data.private_snapshot ? 'Private dependencies withheld' : data.dependencies.length === 0 ? 'No external dependencies detected' : 'No matching dependencies'}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
