import { ArrowLeft, ArrowRight, CircleCheck, CircleAlert, Github, FileArchive } from 'lucide-react';
import type { VerifyRepoResponse } from '../types';

interface Props {
  data: VerifyRepoResponse | null;
  onProceedToAnalyze: () => void;
  onBack: () => void;
  loading: boolean;
}

export function VerificationSection({ data, onProceedToAnalyze, onBack, loading }: Props) {
  if (!data) return null;
  const imported = data.valid && data.accessible && Boolean(data.session_id);
  const archive = data.owner === 'Local Archive';
  const name = archive || !data.owner ? data.repo_name : data.owner + '/' + data.repo_name;
  return (
    <section className="max-w-4xl mx-auto py-6">
      <button disabled={loading} onClick={onBack} className="flex items-center gap-2 py-2 text-neutral-600 hover:text-black">
        <ArrowLeft size={16}/>Back
      </button>
      <div className="nothing-card mt-3 rounded-2xl p-7 sm:p-9">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div className="min-w-0">
            <div role={imported ? 'status' : 'alert'} className={`mb-2 flex items-center gap-2 text-sm font-medium ${imported ? 'text-emerald-800' : 'text-red-700'}`}>
              {imported ? <><CircleCheck size={17}/>Import checks passed</> : <><CircleAlert size={17}/>Import failed</>}
            </div>
            <h2 className="font-bold">{name || 'Check the repository URL'}</h2>
          </div>
          {imported && <button className="primary" onClick={onProceedToAnalyze} disabled={loading}>
            {loading ? 'Analyzing…' : 'Analyze stack'}<ArrowRight size={17}/>
          </button>}
        </div>
        {imported ? (
          <div className="mt-6 flex flex-wrap gap-x-7 gap-y-3 border-t border-neutral-200 pt-5 text-sm text-neutral-600">
            <span className="flex items-center gap-2">{archive ? <><FileArchive size={16}/>ZIP archive</> : <><Github size={16}/>GitHub</>}</span>
            {!archive && data.default_branch && <span>Branch <strong className="ml-1 text-neutral-900">{data.default_branch}</strong></span>}
            <span>{data.size_kb > 0 ? data.size_kb.toLocaleString() + ' KB' : 'Under 1 KB'}</span>
            {!archive && data.stars > 0 && <span>{data.stars.toLocaleString()} stars</span>}
          </div>
        ) : <p className="mt-3 text-neutral-600">{data.message}</p>}
      </div>
    </section>
  );
}
