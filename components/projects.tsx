'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import type { Shared } from './workbench';
import { Notice, PageHead, SectionHead } from './ui';

export const Projects = ({ user, workspace, refresh }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [projects, setProjects] = useState<{ id: string; name: string; role: string }[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const load = async () => setProjects((await api<{ projects: typeof projects }>('/projects')).projects);
  useEffect(() => { load().catch(exc => setError(exc.message)); }, []);
  const action = async (path: string, body: unknown, reload = false) => { setBusy(true); setError(''); try { await api(path, body); if (reload) window.location.reload(); else { await load(); await refresh(); } } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } };
  return <><PageHead title={strings.s329} description={t("Project membership controls every dataset, experiment, artifact and review.")} />{user.public_demo && <Notice>{t("Public demo workspace: shared with all visitors. Use sample data only.")}</Notice>}{error && <Notice kind="warning">{error}</Notice>}<div className="panel"><SectionHead title={strings.s330} />{projects.map(project => <div className="form-actions" key={project.id}><strong>{project.name}</strong><span>{project.role}</span><button className="button" disabled={busy || project.id === user.project_id} onClick={() => action(`/projects/${project.id}/select`, {}, true)}>{project.id === user.project_id ? strings.s331 : strings.s332}</button></div>)}{user.role === 'owner' && !user.public_demo && <form onSubmit={event => { event.preventDefault(); void action('/projects', Object.fromEntries(new FormData(event.currentTarget))); }}><label>{strings.s333}<input name="name" minLength={2} maxLength={150} required /></label><button className="button" disabled={busy}>{strings.s334}</button></form>}</div>{user.role === 'owner' && !user.public_demo && <div className="panel"><SectionHead title={strings.s335}>{strings.s336}</SectionHead>{workspace.members.map(member => <div className="form-actions" key={member.id}><span>{member.email} · {member.role}</span>{member.id !== user.id && <button className="button" disabled={busy} onClick={() => action(`/members/${member.id}/revoke`, {})}>{strings.s337}</button>}</div>)}<form onSubmit={event => { event.preventDefault(); void action('/projects/memberships', Object.fromEntries(new FormData(event.currentTarget))); }}><label>{strings.s338}<input name="email" type="email" required /></label><label>{strings.s339}<select name="role"><option value="reviewer">{strings.s340}</option><option value="owner">{strings.s341}</option></select></label><button className="button" disabled={busy}>{strings.s342}</button></form></div>}{!user.public_demo && <div className="panel"><SectionHead title={strings.s343}>{strings.s344}</SectionHead><form onSubmit={event => { event.preventDefault(); void action('/auth/password', Object.fromEntries(new FormData(event.currentTarget)), true); }}><label>{strings.s345}<input name="current_password" type="password" autoComplete="current-password" required /></label><label>{strings.s346}<input name="new_password" type="password" minLength={12} maxLength={256} autoComplete="new-password" required /></label><button className="button" disabled={busy}>{strings.s347}</button></form><button className="text-button" disabled={busy} onClick={() => action('/auth/revoke-sessions', {}, true)}>{strings.s348}</button></div>}</>;
};
