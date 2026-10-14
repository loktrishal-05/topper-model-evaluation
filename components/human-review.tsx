'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { ArrowRight, EyeSlash, CheckCircle } from '@phosphor-icons/react';
import { api } from '@/lib/api';
import type { Assignment, Task } from '@/lib/types';
import type { Shared } from './workbench';
import { Empty, Loading, Notice, PageHead, SectionHead } from './ui';

export const HumanReview = ({ refresh, notify }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [history, setHistory] = useState<(Assignment & { id: string; scores: Record<string, number>; choice: string; note: string; correction_revision: number })[]>([]);
  const [correction, setCorrection] = useState<{ id: string; revision: number } | null>(null);
  const [reason, setReason] = useState('');
  const [inbox, setInbox] = useState<{ tasks: Task[]; completed: number } | null>(null);
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [currentTask, setCurrentTask] = useState<Task | null>(null);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [choice, setChoice] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const loadInbox = async () => { setInbox(await api('/review/inbox')); setHistory((await api<{ ratings: typeof history }>('/review/mine')).ratings); };
  useEffect(() => { loadInbox().catch((exc) => setError(exc.message)); }, []);
  const loadTask = async (task: Task) => {
    setBusy(true); setError('');
    try { setAssignment(await api<Assignment>(`/review/${task.experiment_id}/${task.case_id}`, {})); setCurrentTask(task); setCorrection(null); setReason(''); setScores({}); setChoice(''); setNote(''); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  };
  return <><PageHead title={strings.s221} description={t("Judge the outputs, not the model names. Your independent view becomes part of the evidence.")} /><div className="blind-banner"><EyeSlash size={22} /><div><strong>{strings.s222}</strong><span>{strings.s223}</span></div><span>{inbox?.completed || 0} {strings.s224}</span></div>{error && <Notice kind="warning">{error}</Notice>}{!assignment && history.length > 0 && <details className="panel"><summary>{strings.s225}</summary>{history.map(item => <div className="form-actions" key={item.id}><span>{item.case_id} {strings.s226}{item.correction_revision}</span><button className="button" onClick={() => { setAssignment(item); setCurrentTask(null); setCorrection({ id: item.id, revision: item.correction_revision }); setScores(item.scores); setChoice(item.choice); setNote(item.note); setReason(''); }}>{strings.s227}</button></div>)}</details>}{!inbox ? <Loading /> : !assignment ? <><SectionHead title={strings.s228} action={<span className="table-caption">{inbox.tasks.length} {t("cases remaining")}</span>}>{strings.s229}</SectionHead>{inbox.tasks.length ? <div className="review-inbox">{inbox.tasks.map((task) => <button key={`${task.experiment_id}-${task.case_id}`} disabled={busy} onClick={() => loadTask(task)}><div><strong>{task.label}</strong><small>{task.synthetic ? strings.s230 : strings.s231} {strings.s232}</small></div><span>{strings.s233}<ArrowRight size={17} /></span></button>)}</div> : <Empty title={strings.s234}>{strings.s235}</Empty>}</> : <form onSubmit={async (event) => { event.preventDefault(); setBusy(true); setError(''); try { await api(correction ? '/review/corrections' : '/review/submit', correction ? { rating_id: correction.id, expected_revision: correction.revision, choice, scores, note, reason } : { assignment_id: assignment.assignment_id, choice, scores, note }); await loadInbox(); await refresh(); notify(t('Independent judgment submitted and preserved.')); setAssignment(null); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}>
    <div className="review-task-head"><h2>{correction ? strings.s236(assignment.case_id) : currentTask?.label}</h2><button type="button" className="button" onClick={() => setAssignment(null)}>{strings.s237}</button></div><div className="panel review-source"><h3>{strings.s238}</h3><p>{assignment.input}</p><h3>{strings.s110}</h3><p>{assignment.reference}</p></div><div className="rubric-note"><strong>{strings.s239}</strong>{Object.entries(assignment.rubric.anchors).map(([value, label]) => <span key={value}>{value} · {label}</span>)}</div><div className="review-output-grid">{(['A', strings.s240] as const).map((letter) => <section className="review-output" key={letter}><div className="review-output-title"><span>{letter}</span><h3>{strings.s241}{letter}</h3><EyeSlash size={18} /></div>{assignment.image_urls ? <img className="evidence-image" src={assignment.image_urls[letter]} alt={strings.s242(letter)} /> : <p>{assignment[letter] || <em>{strings.s111}</em>}</p>}{(['faithfulness', 'clarity'] as const).map((criterion) => <fieldset key={criterion}><legend>{t(criterion)}</legend><p>{assignment.rubric[criterion]}</p><div className="rating-scale">{[1, 2, 3, 4, 5].map((value) => <label className={scores[`${letter}_${criterion}`] === value ? 'selected' : ''} key={value}><input type="radio" required name={`${letter}_${criterion}`} value={value} checked={scores[`${letter}_${criterion}`] === value} onChange={() => setScores({ ...scores, [`${letter}_${criterion}`]: value })} />{value}</label>)}</div></fieldset>)}</section>)}</div><div className="panel preference"><h3>{strings.s243}</h3><div className="preference-options">{[['A', strings.s244], ['B', strings.s245], ['tie', strings.s246], ['cannot_determine', strings.s247]].map(([value, label]) => <label className={choice === value ? 'selected' : ''} key={value}><input type="radio" required name="choice" value={value} checked={choice === value} onChange={() => setChoice(value)} />{label}</label>)}</div><label>{strings.s248}<textarea value={note} maxLength={3000} onChange={(event) => setNote(event.target.value)} placeholder={strings.s249} /></label><div>{correction && <label>{strings.s250}<textarea value={reason} minLength={10} maxLength={3000} required onChange={event => setReason(event.target.value)} /></label>}</div><div className="form-actions"><button className="button primary" disabled={busy || Object.keys(scores).length < 4 || !choice}><CheckCircle size={18} />{busy ? t('Submitting…') : correction ? strings.s251 : strings.s252}</button><span className="small-note">{strings.s253}</span></div></div>
  </form>}</>;
};
