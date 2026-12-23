import { useEffect, useState } from 'react';
import { listPrivateRepositories, connectPrivateRepository } from '../services/api';

export function PrivateRepository({ disabled }: { disabled: boolean }) {
  const [choices, setChoices] = useState<{id: number; name: string}[]>([]);
  const [selected, setSelected] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  useEffect(() => {
    let current = true;
    listPrivateRepositories().then(items => {
      if (current) setChoices(items);
    }).catch(() => {
      if (current) setMessage('Private repository access is unavailable.');
    });
    return () => { current = false; };
  }, []);

  async function authorize() {
    setBusy(true);
    setMessage('');
    try {
      await connectPrivateRepository(Number(selected));
    } catch {
      setBusy(false);
      setMessage('Connection failed. Check your organization access and try again.');
    }
  }

  if (!choices.length && !message) return null;
  return (
    <section className="nothing-card rounded-2xl p-5 w-full max-w-4xl mx-auto my-4">
      <h2 className="font-bold">Private GitHub repository</h2>
      <p className="my-2 text-sm">Authorize one read-only snapshot of the default branch. GitHub will confirm your account. Never enter a token here.</p>
      {choices.length > 0 && <div className="flex flex-wrap gap-3">
        <select aria-label="Approved repository" className="border rounded-lg p-2 max-w-full"
          value={selected} disabled={busy || disabled} onChange={e => setSelected(e.target.value)}>
          <option value="">Select an approved repository</option>
          {choices.map(repo => <option key={repo.id} value={repo.id}>{repo.name}</option>)}
        </select>
        <button type="button" className="bg-black text-white rounded-lg px-4 py-2 disabled:opacity-50"
          disabled={!selected || busy || disabled} onClick={authorize}>
          {busy ? 'Connecting...' : 'Connect with GitHub'}
        </button>
      </div>}
      {message && <p role="alert">{message}</p>}
    </section>
  );
}
