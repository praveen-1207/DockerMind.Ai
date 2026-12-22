import React from 'react';
import { Check } from 'lucide-react';

export type WorkflowStage =
  | 'input'
  | 'verified'
  | 'analyzed'
  | 'configured'
  | 'audited'
  | 'building'
  | 'fixing'
  | 'reported';

interface ProgressTrackerProps {
  currentStage: WorkflowStage;
  maxUnlockedStage: WorkflowStage;
  onSelectStage: (stage: WorkflowStage) => void;
}

const STAGES: { id: WorkflowStage; num: string; label: string }[] = [
  { id: 'input', num: '01', label: 'SOURCE' },
  { id: 'verified', num: '02', label: 'VERIFY' },
  { id: 'analyzed', num: '03', label: 'STACK' },
  { id: 'configured', num: '04', label: 'DOCKER' },
  { id: 'audited', num: '05', label: 'SECURITY' },
  { id: 'building', num: '06', label: 'CHECK' },
  { id: 'reported', num: '07', label: 'REPORT' },
];

export const ProgressTracker: React.FC<ProgressTrackerProps> = ({
  currentStage,
  maxUnlockedStage,
  onSelectStage,
}) => {
  const stageOrder: WorkflowStage[] = [
    'input',
    'verified',
    'analyzed',
    'configured',
    'audited',
    'building',
    'fixing',
    'reported',
  ];

  const getStageIndex = (stage: WorkflowStage) => {
    if (stage === 'fixing') return 5;
    if (stage === 'reported') return 6;
    return stageOrder.indexOf(stage);
  };

  const currentIndex = getStageIndex(currentStage);
  const maxUnlockedIndex = getStageIndex(maxUnlockedStage);

  return (
    <div className="w-full bg-white/95 border border-black/10 rounded-xl p-2.5 my-6 backdrop-blur-xl shadow-xs">
      <div className="flex items-center justify-between gap-1 overflow-x-auto scrollbar-none px-1">
        {STAGES.map((s, idx) => {
          const isCompleted = idx < currentIndex;
          const isCurrent = idx === currentIndex;
          const isUnlocked = idx <= maxUnlockedIndex;

          return (
            <React.Fragment key={s.id}>
              <button
                type="button"
                disabled={!isUnlocked}
                onClick={() => onSelectStage(s.id)}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono transition-all text-left whitespace-nowrap cursor-pointer disabled:cursor-not-allowed ${
                  isCurrent
                    ? 'bg-neutral-50 border border-[#D71920] text-black shadow-[0_0_12px_rgba(215,25,32,0.15)]'
                    : isCompleted
                    ? 'text-neutral-700 hover:text-black hover:bg-neutral-100'
                    : isUnlocked
                    ? 'text-neutral-500 hover:text-neutral-900'
                    : 'text-neutral-300 opacity-60'
                }`}
              >
                <span
                  className={`w-5 h-5 rounded flex items-center justify-center text-[10px] font-bold ${
                    isCurrent
                      ? 'bg-[#D71920] text-white shadow-xs'
                      : isCompleted
                      ? 'bg-neutral-900 text-white'
                      : 'bg-neutral-100 text-neutral-400 border border-black/10'
                  }`}
                >
                  {isCompleted ? <Check className="w-3 h-3" /> : s.num}
                </span>

                <span className="font-bold tracking-wider text-[11px]">
                  {s.label}
                </span>
              </button>

              {idx < STAGES.length - 1 && (
                <div
                  className={`h-px w-4 sm:w-6 shrink-0 ${
                    idx < currentIndex ? 'bg-neutral-400' : 'bg-neutral-200'
                  }`}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
