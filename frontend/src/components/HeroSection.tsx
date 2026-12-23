import { useState, useRef } from 'react';
import { ArrowRight, FileArchive, Github, Link2, LoaderCircle, ShieldCheck, Upload } from 'lucide-react';
import { SAMPLE_PROJECTS } from '../services/api';
import { ContainerMark } from './ContainerMark';

interface Props {
  onVerifyUrl: (url: string) => void;
  onUploadZip: (file: File) => void;
  loading: boolean;
}

export function HeroSection({ onVerifyUrl, onUploadZip, loading }: Props) {
  const [zip, setZip] = useState(false);
  const [url, setUrl] = useState('');
  const [dragging, setDragging] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  const upload = (file?: File) => {
    setDragging(false);
    if (file && !loading) onUploadZip(file);
  };

  return (
    <section className="landing" aria-labelledby="project-heading">
      <ContainerMark/>
      <h1 id="project-heading">Dockerize your <span>project.</span></h1>
      <p className="intro">Generate a Dockerfile and Compose file, then check for security issues.</p>
      <div className="import-card" aria-busy={loading}>
        <div className="source-switch" role="group" aria-label="Project source">
          <button disabled={loading} aria-pressed={!zip} onClick={() => setZip(false)}><Github size={18}/>GitHub repository</button>
          <button disabled={loading} aria-pressed={zip} onClick={() => setZip(true)}><FileArchive size={18}/>Upload ZIP</button>
        </div>
        {zip ? (
          <div className="source-body">
            <input ref={picker} type="file" hidden accept=".zip" onChange={e => {
              upload(e.target.files?.[0]);
              e.target.value = '';
            }}/>
            <button type="button" className="drop-area" data-dragging={dragging} disabled={loading}
              onClick={() => picker.current?.click()}
              onDragOver={e => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={e => { e.preventDefault(); upload(e.dataTransfer.files[0]); }}>
              {loading ? <LoaderCircle className="animate-spin"/> : <Upload/>}
              <strong>{loading ? 'Uploading project…' : 'Drop a ZIP here or choose a file'}</strong>
              <span>Include the project root and dependency files. Leave out secrets.</span>
              <span>Up to 500 entries. 10 MiB hosted, 50 MiB locally.</span>
            </button>
          </div>
        ) : (
          <form className="source-body" onSubmit={e => {e.preventDefault(); if (!loading && url.trim()) onVerifyUrl(url.trim());}}>
            <label htmlFor="repo-url">Public repository URL</label>
            <div className="source-row">
              <div className="repo-field">
                <Link2 size={19}/>
                <input id="repo-url" type="url" autoComplete="off" required disabled={loading} value={url} spellCheck={false}
                  placeholder="https://github.com/owner/repository" onChange={e => setUrl(e.target.value)}/>
              </div>
              <button type="submit" className="primary" disabled={loading}>
                {loading ? <>Importing… <LoaderCircle size={17} className="animate-spin"/></> : <>Import project <ArrowRight size={17}/></>}
              </button>
            </div>
            <div className="samples">
              <span>Try a sample</span>
              {SAMPLE_PROJECTS.map(sample => (
                <button type="button" disabled={loading} key={sample.url} onClick={() => {
                  setUrl(sample.url);
                  onVerifyUrl(sample.url);
                }}><Github size={14}/>{sample.name}</button>
              ))}
            </div>
          </form>
        )}
      </div>
      <p className="safety-note"><ShieldCheck size={16}/>Your code is analyzed without running it.</p>
    </section>
  );
}
