import React, { useState, useRef } from 'react';
import { Github, Upload, ArrowRight, FolderArchive } from 'lucide-react';
import { SAMPLE_PROJECTS } from '../services/api';

interface HeroSectionProps {
  onVerifyUrl: (url: string) => void;
  onUploadZip: (file: File) => void;
  loading: boolean;
}

export const HeroSection: React.FC<HeroSectionProps> = ({
  onVerifyUrl,
  onUploadZip,
  loading,
}) => {
  const [inputMode, setInputMode] = useState<'url' | 'zip'>('url');
  const [repoUrl, setRepoUrl] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputMode === 'url' && repoUrl.trim()) {
      onVerifyUrl(repoUrl.trim());
    } else if (inputMode === 'zip' && selectedFile) {
      onUploadZip(selectedFile);
    }
  };

  const handleSelectSample = (url: string) => {
    setInputMode('url');
    setRepoUrl(url);
    onVerifyUrl(url);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (file.name.toLowerCase().endsWith('.zip')) {
        setSelectedFile(file);
        setInputMode('zip');
        onUploadZip(file);
      }
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      onUploadZip(file);
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-6 animate-fade-in">
      {/* Title Header with Nothing Industrial Aesthetic */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-neutral-100 border border-black/10 text-xs font-mono text-neutral-600 mb-4 shadow-2xs">
          <span className="w-2 h-2 rounded-full bg-[#D71920]" />
          <span>ZERO-COST CONTAINER ENGINE</span>
          <span className="text-neutral-400">/</span>
          <span className="text-black font-bold">STAGE 01</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-black tracking-tight text-black uppercase text-balance mb-3">
          Dockerize Your Project.{' '}
          <span className="text-[#D71920] underline decoration-[#D71920]/40 decoration-wavy decoration-2">
            Instantly.
          </span>
        </h1>

        <p className="text-sm sm:text-base text-neutral-600 max-w-xl mx-auto font-mono text-balance">
          Paste a public GitHub repo or upload code. We detect your stack, generate Dockerfile & compose, and auto-fix build errors locally.
        </p>
      </div>

      {/* Main Glassmorphic Card (Nothing White Edition: Frosted white + hairline border) */}
      <div className="nothing-card rounded-2xl p-6 sm:p-8 relative overflow-hidden shadow-xl">
        {/* Subtle red corner glow */}
        <div className="absolute top-0 right-0 w-48 h-48 bg-[#D71920]/5 blur-3xl pointer-events-none" />

        {/* Input Switcher (Segmented Nothing control) */}
        <div className="flex items-center gap-2 mb-6 p-1 bg-neutral-100 rounded-xl border border-black/10 w-fit">
          <button
            type="button"
            onClick={() => setInputMode('url')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-mono uppercase tracking-wider transition-all cursor-pointer ${
              inputMode === 'url'
                ? 'bg-white text-black font-bold border border-black/15 shadow-xs'
                : 'text-neutral-600 hover:text-black'
            }`}
          >
            <Github className="w-3.5 h-3.5 text-[#D71920]" />
            <span>GitHub Repository</span>
          </button>

          <button
            type="button"
            onClick={() => setInputMode('zip')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-mono uppercase tracking-wider transition-all cursor-pointer ${
              inputMode === 'zip'
                ? 'bg-white text-black font-bold border border-black/15 shadow-xs'
                : 'text-neutral-600 hover:text-black'
            }`}
          >
            <FolderArchive className="w-3.5 h-3.5 text-[#D71920]" />
            <span>Upload ZIP</span>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {inputMode === 'url' ? (
            <div>
              <label className="block text-xs font-mono uppercase text-neutral-600 mb-2 font-medium">
                Public GitHub Repository URL
              </label>
              <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative flex-1">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-neutral-400">
                    <Github className="w-4 h-4" />
                  </div>
                  <input
                    type="url"
                    required
                    placeholder="https://github.com/tiangolo/fastapi"
                    value={repoUrl}
                    onChange={(e) => setRepoUrl(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 bg-white border border-black/15 rounded-xl text-sm text-black placeholder-neutral-400 focus:outline-none focus:border-[#D71920] focus:ring-1 focus:ring-[#D71920] transition-colors font-mono shadow-2xs"
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading || !repoUrl.trim()}
                  className="px-7 py-3 rounded-xl bg-[#D71920] hover:bg-[#b8141a] disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-mono font-bold uppercase tracking-wider flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(215,25,32,0.25)] transition-all cursor-pointer shrink-0"
                >
                  {loading ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      <span>Verifying...</span>
                    </>
                  ) : (
                    <>
                      <span>Analyze Project</span>
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </div>
            </div>
          ) : (
            <div>
              <input
                type="file"
                ref={fileInputRef}
                accept=".zip"
                onChange={handleFileChange}
                className="hidden"
              />
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all ${
                  isDragging
                    ? 'border-[#D71920] bg-neutral-100'
                    : 'border-black/15 hover:border-black/30 bg-neutral-50/80'
                }`}
              >
                <Upload className="w-8 h-8 text-[#D71920] mx-auto mb-3" />
                <div className="text-sm font-mono font-bold text-black">
                  {selectedFile ? selectedFile.name : 'Click to select or drag and drop .ZIP file'}
                </div>
                <div className="text-xs font-mono text-neutral-500 mt-1">
                  Automatic Zip Slip defense (Max 50MB · Up to 500 files)
                </div>
              </div>
            </div>
          )}
        </form>

        {/* 1-Click Sample Projects */}
        <div className="mt-6 pt-5 border-t border-black/10">
          <div className="text-xs font-mono text-neutral-600 mb-3 flex items-center gap-2 font-medium">
            <span className="text-neutral-400">//</span>
            <span>1-Click Test Scenarios:</span>
          </div>
          <div className="flex flex-wrap gap-2.5">
            {SAMPLE_PROJECTS.map((sample) => (
              <button
                key={sample.name}
                type="button"
                onClick={() => handleSelectSample(sample.url)}
                disabled={loading}
                className="px-3 py-1.5 rounded-lg text-xs font-mono bg-neutral-100 hover:bg-neutral-200/80 text-neutral-800 hover:text-black border border-black/10 transition-all flex items-center gap-2 cursor-pointer group shadow-2xs"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-neutral-400 group-hover:bg-[#D71920] transition-colors" />
                <span className="font-medium">{sample.name}</span>
                <span className="text-neutral-500 text-[10px]">({sample.badge})</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
