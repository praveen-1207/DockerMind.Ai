import { RefreshCw } from 'lucide-react';
import type { HealthStatus } from '../types';
import { Panel } from './Panel';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  health: HealthStatus | null;
  onRefresh: () => void;
  loading: boolean;
}

export function EngineStatusModal({ isOpen, onClose, health, onRefresh, loading }: Props) {
  if (!isOpen) return null;
  return (
    <Panel title="Service status" onClose={onClose}>
      <dl className="divide-y divide-neutral-200 text-sm" aria-live="polite">
        <div className="flex justify-between py-4"><dt>Project analysis</dt><dd className="font-semibold">{loading ? 'Checking…' : health ? 'Connected' : 'Unavailable'}</dd></div>
        <div className="flex justify-between py-4"><dt>AI security tips</dt><dd className="font-semibold">{!health ? 'Unknown' : health.ai_error ? 'Unavailable' : 'Configured'}</dd></div>
      </dl>
      <p className="text-sm leading-relaxed text-neutral-600">{!health ? 'Check your connection and try again.' : health.ai_error ? 'You can still generate files and run security checks without AI.' : 'Tips use only the project language. Your source code stays out of AI requests.'}</p>
      <button className="primary mt-6" disabled={loading} onClick={onRefresh}><RefreshCw size={16} className={loading ? 'animate-spin' : ''}/>Refresh status</button>
    </Panel>
  );
}
