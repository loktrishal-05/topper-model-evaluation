'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useState } from 'react';
import { api } from '@/lib/api';
import type { Experiment } from '@/lib/types';
import { Notice, SectionHead } from './ui';

type Props = { experiment: Experiment; refresh: () => Promise<void> };

export const StudyControls = ({ experiment, refresh }: Props) => {
  const { strings, copy, t, locale } = useI18n();

  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const study = experiment.study;
  return <div className="panel"><SectionHead title={strings.s194}>{strings.s195}</SectionHead>{study ? <><p>{study.case_ids.length} {strings.s196}{study.rubric.version}</p><details><summary>{strings.s197}</summary><pre>{JSON.stringify(study, null, 2)}</pre></details></> : <form onSubmit={async event => {
    event.preventDefault(); const form = new FormData(event.currentTarget); setBusy(true); setError('');
    try { await api(`/experiments/${experiment.id}/study`, { sample_size: Number(form.get('sample_size')), seed: Number(form.get('seed')), rubric_version: form.get('rubric_version') }); await refresh(); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  }}><div className="form-grid"><label>{strings.s198}<input name="sample_size" type="number" min={2} max={Math.min(2000, experiment.case_count)} defaultValue={Math.min(experiment.case_count, 30)} required /></label><label>{strings.s199}<input name="seed" type="number" min={0} max={2147483647} defaultValue={42} required /></label><label>{strings.s200}<select name="rubric_version"><option>{experiment.manifest.dataset.task === 'text-to-image' ? t('image-alignment-quality-v1') : t('faithfulness-clarity-v1')}</option></select></label></div><button className="button" disabled={busy}>{strings.s201}</button></form>}{error && <Notice kind="warning">{error}</Notice>}{experiment.human?.weighted_agreement && <details><summary>{strings.s202}</summary><pre>{JSON.stringify(experiment.human.weighted_agreement, null, 2)}</pre></details>}<SectionHead title={strings.s203}>{strings.s204}</SectionHead>{experiment.adjudication?.map(item => <form className="panel" key={item.evidence_checksum} onSubmit={async event => {
    event.preventDefault(); const form = new FormData(event.currentTarget); setBusy(true); setError('');
    try { await api(`/experiments/${experiment.id}/adjudication`, { case_id: item.case_id, evidence_checksum: item.evidence_checksum, choice: form.get('choice'), reason: form.get('reason') }); await refresh(); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  }}><strong>{item.case_id} · {item.resolved ? t('Resolved') : strings.s205}</strong><details><summary>{strings.s206}</summary><pre>{JSON.stringify(item.evidence, null, 2)}</pre></details>{!item.resolved && <><label>{strings.s207}<select name="choice"><option value="candidate">{strings.s058}</option><option value="baseline">{strings.s056}</option><option value="tie">{strings.s208}</option><option value="cannot_determine">{strings.s209}</option></select></label><label>{strings.s210}<textarea name="reason" minLength={10} maxLength={3000} required /></label><button className="button" disabled={busy}>{strings.s211}</button></>}</form>)}</div>;
};

export const QualityExceptions = ({ experiment, refresh }: Props) => {
  const { strings, copy, t, locale } = useI18n();

  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const checks = experiment.decision.checks.filter(c => c.status === 'FAIL' && (['Practical improvement', 'Uncertainty floor'].includes(c.name) || c.name.startsWith('Protected slice ')));
  return <div className="panel"><SectionHead title={strings.s215}>{strings.s216}</SectionHead>{experiment.decision.exceptions?.map(item => <details key={item.id}><summary>{item.check_name} {strings.s217}{item.approver}</summary><p>{item.reason}</p><pre>{JSON.stringify(item.policy, null, 2)}</pre><code>{item.policy_checksum}</code></details>)}{checks.length > 0 && <form onSubmit={async event => { event.preventDefault(); setBusy(true); setError(''); const data = new FormData(event.currentTarget); try { await api(`/experiments/${experiment.id}/exceptions`, Object.fromEntries(data)); await refresh(); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><label>{strings.s218}<select name="check_name">{checks.map(c => <option key={c.name}>{c.name}</option>)}</select></label><label>{strings.s219}<textarea name="reason" minLength={20} maxLength={3000} required /></label><button className="button" disabled={busy}>{strings.s220}</button></form>}{error && <Notice kind="warning">{error}</Notice>}</div>;
};
