import { Check } from 'lucide-react';

export type WorkflowStage = 'input' | 'verified' | 'analyzed' | 'configured' | 'audited' | 'building' | 'fixing' | 'reported';

interface Props {
  currentStage: WorkflowStage;
  maxUnlockedStage: WorkflowStage;
  onSelectStage: (stage: WorkflowStage) => void;
  showChecks: boolean;
  disabled: boolean;
}

const steps: [WorkflowStage, string][] = [
  ['input', 'Source'], ['verified', 'Import'], ['analyzed', 'Stack'], ['configured', 'Files'],
  ['audited', 'Security'], ['building', 'Check'], ['reported', 'Report'],
];

export function ProgressTracker({ currentStage, maxUnlockedStage, onSelectStage, showChecks, disabled }: Props) {
  const index = (stage: WorkflowStage) => steps.findIndex(([id]) => id === (stage === 'fixing' ? 'building' : stage));
  const current = index(currentStage);
  const available = index(maxUnlockedStage);
  const visible = steps.slice(0, showChecks || current >= 5 ? 7 : 5);
  return (
    <nav className="mx-auto mt-3 mb-2 w-full max-w-4xl rounded-2xl border border-neutral-200 bg-white p-2 shadow-xs" aria-label="Project steps">
      <div className="hidden md:flex items-center justify-between">
        {visible.map(([stage, label], i) => (
          <button key={stage} onClick={() => onSelectStage(stage)} disabled={disabled || i > available}
            aria-current={current === i ? 'step' : undefined}
            className={`flex items-center gap-2 rounded-lg py-2 px-3 text-sm font-medium ${current === i ? 'bg-red-50 text-[#b5141b]' : i > available ? 'text-neutral-500' : 'hover:bg-neutral-100'}`}>
            <span className={`grid place-items-center w-5 h-5 rounded-full text-xs ${current === i ? 'bg-[#d71920] text-white' : 'bg-neutral-100'}`}>
              {i < current ? <Check size={13}/> : i+1}
            </span>
            {label}
          </button>
        ))}
      </div>
      <div className="flex items-center justify-between px-2 md:hidden">
        <span className="text-sm text-neutral-600">Step {current+1} of {visible.length}</span>
        <select className="p-2 text-sm font-semibold" aria-label="Go to step" value={steps[current][0]} disabled={disabled}
          onChange={e => onSelectStage(e.target.value as WorkflowStage)}>
          {visible.map(([stage, label], i) => <option key={stage} value={stage} disabled={i > available}>{label}</option>)}
        </select>
      </div>
    </nav>
  );
}
