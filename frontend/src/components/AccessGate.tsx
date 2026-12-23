import { useEffect, useState } from 'react';
import { LockKeyhole } from 'lucide-react';
import App from '../App';
import type { HealthStatus } from '../types';
import { AccessLocked, AccessRequired, fetchHealth, signOut } from '../services/api';

export function AccessGate() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [needsCode, setNeedsCode] = useState(false);
  const [pending, setPending] = useState(true);
  const [message, setMessage] = useState('');

  async function check(code = '') {
    setPending(true);
    setMessage('');
    try {
      const result = await fetchHealth(code);
      setNeedsCode(Boolean(code));
      setHealth(result);
    } catch (error) {
      setNeedsCode(error instanceof AccessRequired);
      if (error instanceof AccessRequired) {
        if (code) setMessage('The code was rejected. Check it or request a new one.');
      } else if (error instanceof AccessLocked) {
        setMessage(error.message);
      } else {
        setMessage('Unable to verify access. Check your connection or organization sign-in.');
      }
    } finally {
      setPending(false);
    }
  }

  useEffect(() => { void check(); }, []);
  if (health) return <App initialHealth={health} onSignOut={needsCode ? signOut : undefined}/>;
  return (
    <main className="grid min-h-screen place-items-center px-5">
      <section className="nothing-card w-full max-w-md rounded-2xl p-7 sm:p-9">
        <LockKeyhole className="mb-4 text-[#d71920]" aria-hidden="true"/>
        <h1 className="mb-3 text-2xl font-bold tracking-tight">DockerMind access</h1>
        {message && <p role="alert" className="mb-4 text-sm text-red-800">{message}</p>}
        {needsCode ? (
          <form method="post" onSubmit={e => {
            e.preventDefault();
            const input = e.currentTarget.elements.namedItem('code') as HTMLInputElement;
            const code = input.value.trim();
            input.value = '';
            void check(code);
          }}>
            <label className="block text-sm font-medium" htmlFor="code">Personal access code</label>
            <input className="my-3 h-12 w-full rounded-lg border border-neutral-300 px-3" autoFocus
              id="code" name="code" type="password" required maxLength={47} autoComplete="off" disabled={pending}/>
            <p className="mb-5 text-sm text-neutral-600">Use the code from your administrator. Refreshing the page signs you out.</p>
            <button className="primary w-full" disabled={pending}>{pending ? 'Checking…' : 'Sign in'}</button>
          </form>
        ) : pending ? <p role="status">Checking access…</p> : <button className="primary" onClick={() => check()}>Retry</button>}
      </section>
    </main>
  );
}
