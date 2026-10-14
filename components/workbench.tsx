'use client';


import { useI18n, LanguageSwitcher } from './localization';
import { strings } from '@/lib/ui-strings';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { Archive as ArchiveBox, ArrowUpRight, ChartBar, ClipboardText, ClockCounterClockwise, Cube, Flask, GearSix, ArrowsLeftRight as GitCompare, MagnifyingGlass, Plus, PlayCircle, SignOut, Stack, UsersThree, X, CheckCircle } from '@phosphor-icons/react';
import { api } from '@/lib/api';
import type { User, Workspace } from '@/lib/types';
import { Badge, Loading, Notice } from './ui';
import { Comparison } from './comparison';
import { Datasets, Experiments, Models, Reports, Settings, Activity, NewExperiment } from './workspace-views';
import { HumanReview } from './human-review';
import { Projects } from './projects';
import { ArtifactVault } from './artifact-vault';
import { Operations } from './operations';
import { Dashboard } from './dashboard';
import { Login } from './auth';
import { Brand } from './brand';

export type View = 'overview' | 'comparison' | 'experiments' | 'datasets' | 'models' | 'artifacts' | 'review' | 'reports' | 'activity' | 'settings' | 'new' | 'projects' | 'operations';
export type Shared = { workspace: Workspace; refresh: () => Promise<void>; notify: (message: string) => void; navigate: (view: View, id?: string) => void; user: User };



export const Workbench = () => {
  const { strings, copy, t, locale } = useI18n();
  const navigation = [
  { id: 'projects', label: strings.s329, icon: Stack },
  { id: 'overview', label: strings.s350, icon: ChartBar },
  { id: 'comparison', label: strings.s351, icon: GitCompare },
  { id: 'experiments', label: strings.s352, icon: Flask },
  { id: 'datasets', label: strings.s353, icon: Stack },
  { id: 'models', label: strings.s354, icon: Cube },
  { id: 'artifacts', label: strings.s355, icon: ArchiveBox },
  { id: 'review', label: strings.s356, icon: UsersThree },
  { id: 'reports', label: strings.s357, icon: ClipboardText },
  { id: 'activity', label: strings.s358, icon: ClockCounterClockwise },
  { id: 'operations', label: strings.s293, icon: GearSix },
] as const;

  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [view, setView] = useState<View>('overview');
  const [experimentId, setExperimentId] = useState<string>();
  const [isChecking, setIsChecking] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [search, setSearch] = useState('');
  const searchRef = useRef<HTMLInputElement>(null);

  const notify = useCallback((text: string) => setMessage(text), []);
  const refresh = useCallback(async () => { setWorkspace(await api<Workspace>('/workspace')); }, []);
  const navigate = useCallback((next: View, id?: string) => { setView(next === 'overview' && id ? 'comparison' : next); setExperimentId(id); setError(''); setSearch(''); window.scrollTo({ top: 0 }); }, []);

  useEffect(() => {
    if (process.env.NEXT_PUBLIC_FRONTEND_PREVIEW === 'true') { setIsChecking(false); return; }
    let alive = true;
    api<User>('/auth/me').then(async (result) => { const data = await api<Workspace>('/workspace'); if (alive) { setWorkspace(data); setUser(result); if (result.role === 'reviewer') setView('review'); } }).catch(() => {}).finally(() => { if (alive) setIsChecking(false); });
    return () => { alive = false; };
  }, [refresh]);
  useEffect(() => { if (user && pathname === '/sign-in') router.replace('/workbench'); }, [user, pathname, router]);
  useEffect(() => {
    const expired = () => { setUser(null); setWorkspace(null); setError(''); };
    window.addEventListener('topper:session-expired', expired);
    return () => window.removeEventListener('topper:session-expired', expired);
  }, []);
  useEffect(() => {
    if (!user) return;
    const timer = setInterval(() => refresh().catch(() => setError(strings.s359)), 6000);
    return () => clearInterval(timer);
  }, [user, refresh]);
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(''), 5000);
    return () => clearTimeout(timer);
  }, [message]);
  useEffect(() => {
    if (user && workspace) document.querySelector<HTMLElement>(strings.s360)?.focus({ preventScroll: true });
    // Move focus only on navigation, not background data refreshes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view]);
  useEffect(() => {
    const handler = (event: KeyboardEvent) => { if ((event.ctrlKey || event.metaKey) && event.key === 'k') { event.preventDefault(); searchRef.current?.focus(); } };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  if (isChecking) return <div className="boot"><Brand /><Loading text={t("Opening your workbench…")} /></div>;
  if (!user) return <Login onLogin={async (result) => { await refresh(); setUser(result); setView(result.role === 'reviewer' ? 'review' : 'overview'); router.replace('/workbench'); }} />;
  const shared: Shared | null = workspace ? { workspace, refresh, notify, navigate, user } : null;
  const selected = experimentId || workspace?.experiments[0]?.id;
  const matches = workspace?.experiments.filter((item) => item.name.toLowerCase().includes(search.toLowerCase())) || [];
  const currentNav = navigation.find((item) => item.id === view)?.label || strings.s361;

  return <div className="app-shell">
    <a className="skip-link" href="#main">{strings.s362}</a>
    <aside className="sidebar">
      <div className="mobile-tools">
        {user.role === 'owner' && <button className="icon-button" aria-label={strings.s363} onClick={() => navigate('settings')}><GearSix size={21} /></button>}
        <button className="icon-button" aria-label={strings.s364} onClick={async () => { try { await api('/auth/logout', {}); setUser(null); setWorkspace(null); } catch (exc) { setError((exc as Error).message); } }}><SignOut size={21} /></button>
      </div>
      <button className="brand" onClick={() => navigate(user.role === 'owner' ? 'overview' : 'review')} aria-label={strings.s365}><Brand /></button>
      <div className="workspace-label"><span className="workspace-avatar">{strings.s366}</span><div>{workspace?.name || 'Project'}<small>{workspace?.demo_mode ? strings.s367 : strings.s368}</small></div></div>
      <nav aria-label={strings.s291}>{navigation.filter((item) => user.role === 'owner' || ['review', 'projects'].includes(item.id)).map(({ id, label, icon: Icon }) => <button key={id} className={`nav-item ${view === id || (id === 'experiments' && view === 'new') ? 'active' : ''}`} onClick={() => navigate(id)} aria-current={view === id ? 'page' : undefined}><img className="nav-art" src={"/brand/" + (id === 'comparison' ? 'compare' : id) + ".webp"} width={28} height={28} alt="" />{label}{id === 'experiments' && <span className="nav-count">{workspace?.experiments.length || 0}</span>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="local-note"><span className="status-dot" /><div>{strings.s369}<small>{strings.s370}</small></div></div>{user.role === 'owner' && <button className={`nav-item ${view === 'settings' ? 'active' : ''}`} onClick={() => navigate('settings')}><GearSix size={20} />{strings.s363}</button>}<div className="profile"><span className="avatar">{user.name.slice(0, 1)}</span><div>{user.name}<small>{t(user.role)}</small></div><button className="icon-button" aria-label={strings.s364} onClick={async () => { try { await api('/auth/logout', {}); setUser(null); setWorkspace(null); } catch (exc) { setError((exc as Error).message); } }}><SignOut size={19} /></button></div></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="breadcrumbs">{strings.s371}<span>/</span> <strong>{currentNav}</strong></div><div className="topbar-right"><LanguageSwitcher /><Link className="guide-link" href="/guide"><PlayCircle size={20} />{t('Watch the guide')}</Link>{user.role === 'owner' && <div className="search-wrap"><MagnifyingGlass size={18} /><input ref={searchRef} aria-label={strings.s372} placeholder={strings.s373} value={search} onChange={(event) => setSearch(event.target.value)} /><kbd>{strings.s374}</kbd>{search && <div className="search-results">{matches.length ? matches.map((item) => <button key={item.id} onClick={() => navigate('overview', item.id)}>{item.name}<ArrowUpRight size={17} /></button>) : <p>{strings.s375}</p>}</div>}</div>}<Badge value={workspace?.demo_mode ? 'Synthetic demo' : 'Private workspace'} /></div></header>
      <main id="main" tabIndex={-1}>{error && <Notice kind="warning">{error}<button className="text-button" onClick={() => refresh().then(() => setError('')).catch((exc) => setError(exc.message))}>{strings.s376}</button></Notice>}
        {!shared ? <Loading /> : view === 'projects' ? <Projects {...shared} /> : view === 'operations' ? <Operations {...shared} /> : view === 'overview' ? <Dashboard {...shared} /> : view === 'comparison' ? <Comparison {...shared} experimentId={selected} /> : view === 'experiments' ? <Experiments {...shared} /> : view === 'datasets' ? <Datasets {...shared} /> : view === 'models' ? <Models {...shared} /> : view === 'artifacts' ? <ArtifactVault {...shared} /> : view === 'new' ? <NewExperiment {...shared} /> : view === 'review' ? <HumanReview {...shared} /> : view === 'reports' ? <Reports {...shared} /> : view === 'activity' ? <Activity {...shared} /> : <Settings {...shared} />}
      </main><footer className="app-footer"><span>{strings.s377}</span><span>{strings.s378}<span className="status-dot" /></span></footer>
    </div>{message && <div className="toast" role="status"><CheckCircle size={21} />{message}<button aria-label={strings.s379} onClick={() => setMessage('')}><X size={18} /></button></div>}
  </div>;
};
