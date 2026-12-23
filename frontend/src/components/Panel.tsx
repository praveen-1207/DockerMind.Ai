import { useEffect, useRef, type ReactNode } from 'react';
import { X } from 'lucide-react';

export function Panel({ title, onClose, children }: {title: string; onClose: () => void; children: ReactNode}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog ref={ref} aria-label={title} onCancel={onClose} className="info-panel"
      onClick={e => { if (e.target === ref.current) onClose(); }}>
      <div className="p-6 sm:p-8">
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-2xl font-bold tracking-tight">{title}</h2>
          <button aria-label="Close" className="rounded-full bg-neutral-100 p-2 hover:bg-neutral-200" onClick={onClose}><X size={18}/></button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
