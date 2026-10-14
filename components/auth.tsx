'use client';


import { useI18n, LanguageSwitcher } from './localization';
import { strings } from '@/lib/ui-strings';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, ArrowUpRight, Eye, EyeSlash, Flask, CheckCircle } from '@phosphor-icons/react';
import { api } from '@/lib/api';
import type { User } from '@/lib/types';
import { copy } from '@/lib/i18n';
import { Brand } from './brand';
import { MediaBackdrop } from './media-backdrop';

const loginClips = ['signin-1', 'signin-2'] as const;
const accessClips = ['signup-1', 'signup-2'] as const;
const frontendPreview = process.env.NEXT_PUBLIC_FRONTEND_PREVIEW === 'true';

export function Login({ onLogin }: { onLogin: (user: User) => Promise<void> }) {
  const { strings, copy, t, locale } = useI18n();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [shown, setShown] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [demo, setDemo] = useState<{ email: string; password: string } | null>(null);
  const [publicDemo, setPublicDemo] = useState(false);
  const c = copy.auth;
  const health = () => api<{ demo_mode: boolean; public_demo?: boolean; demo_credentials?: { email: string; password: string } }>('/health').then(result => { setDemo(result.demo_credentials || (result.demo_mode ? { email: 'demo@topper.local', password: 'topper-demo-2026' } : null)); setPublicDemo(!!result.public_demo); setError(''); }).catch(() => setError(c.offline));
  useEffect(() => { if (!frontendPreview) void health(); }, []);
  const signIn = async (address: string, secret: string) => {
    if (busy) return;
    setBusy(true); setError('');
    try { await onLogin(await api<User>('/auth/login', { email: address, password: secret })); }
    catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  };
  return <main className="auth-page"><MediaBackdrop clips={loginClips} cycle priority controls /><div className="auth-veil" /><div className="auth-language"><LanguageSwitcher /></div>
    <Link href="/" className="auth-home" aria-label={c.back}><ArrowLeft size={18} /><Brand /></Link>
    <div className="auth-composition"><section className="auth-story"><h1>{c.story}</h1><p>{c.storyBody}</p><img src="/brand/compare.webp" alt="" width={160} height={160} /></section>
      <section className="auth-card" aria-labelledby="auth-title"><h2 id="auth-title">{c.title}</h2><p>{c.body}</p>
        {frontendPreview && <div className="auth-preview" role="status"><strong>{c.preview}</strong><p>{c.previewBody}</p></div>}
        <form onSubmit={event => { event.preventDefault(); void signIn(email, password); }} aria-busy={busy}>
          <label htmlFor="email">{c.email}</label><input id="email" name="email" type="email" autoComplete="username" value={email} onChange={event => setEmail(event.target.value)} disabled={frontendPreview} required />
          <label htmlFor="password">{c.password}</label><div className="password-field"><input id="password" name="password" type={shown ? 'text' : 'password'} autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} disabled={frontendPreview} required /><button type="button" aria-label={shown ? c.hide : c.show} aria-pressed={shown} onClick={() => setShown(value => !value)}>{shown ? <EyeSlash size={20} /> : <Eye size={20} />}</button></div>
          {error && <div className="auth-error" role="alert">{error}{error === c.offline && <button type="button" className="text-button" onClick={() => void health()}>{c.retry}</button>}</div>}
          <button type="submit" className="button primary full" disabled={busy || frontendPreview}>{busy ? c.busy : c.submit}<ArrowUpRight size={19} /></button>
        </form>
        {demo && <div className="auth-demo"><button type="button" className="button full" disabled={busy} onClick={() => { setEmail(demo.email); setPassword(demo.password); setError(''); }}><Flask size={19} />{c.demoFill}</button><p>{publicDemo ? t('Public demo workspace: shared with all visitors. Use sample data only.') : c.demoNote}</p></div>}
        <div className="auth-access"><span>{c.join}</span><Link href="/sign-up">{c.access}<ArrowUpRight size={15} /></Link></div>
      </section>
    </div>
  </main>;
}

export function Access() {
  const { strings, copy, t, locale } = useI18n();

  const c = copy.auth;
  return <main className="auth-page access-page"><MediaBackdrop clips={accessClips} cycle priority controls /><div className="auth-veil" /><div className="auth-language"><LanguageSwitcher /></div><Link href="/" className="auth-home" aria-label={c.back}><ArrowLeft size={18} /><Brand /></Link><div className="auth-composition"><section className="auth-story"><h1>{c.accessTitle}</h1><p>{c.accessBody}</p><img src="/brand/projects.webp" alt="" width={160} height={160} /></section><section className="auth-card"><Brand compact /><h2>{c.access}</h2><ol className="access-steps">{c.accessSteps.map(step => <li key={step}><CheckCircle size={21} /><span>{step}</span></li>)}</ol><p className="access-note">{c.provisioned}</p><Link href="/sign-in" className="button primary full">{c.continue}<ArrowUpRight size={19} /></Link></section></div></main>;
}
