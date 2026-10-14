'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { ArrowDown, ArrowUpRight, CheckCircle, DownloadSimple, Eye, FileText, Plus, ShieldCheck, WarningCircle, XCircle } from '@phosphor-icons/react';
import { api, date, delta, downloadJson, score } from '@/lib/api';
import type { Decision, Experiment, Gates, Report } from '@/lib/types';
import type { Shared } from './workbench';
import { Badge, Empty, Loading, Notice, PageHead, SectionHead } from './ui';

import { StudyControls, QualityExceptions } from './governance';
import { ArtifactImage } from './artifact-image';
import { EvidenceRecords } from './evidence-records';

export const Comparison = ({ experimentId, ...shared }: Shared & { experimentId?: string }) => {
  const { strings, copy, t, locale } = useI18n();

  const { workspace, navigate, refresh, notify } = shared;
  const [detail, setDetail] = useState<Experiment | null>(null);
  const [tab, setTab] = useState('comparison');
  const [slice, setSlice] = useState('all');
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const current = workspace.experiments.find((item) => item.id === experimentId);
  useEffect(() => {
    if (!experimentId) return;
    let alive = true;
    api<Experiment>(`/experiments/${experimentId}`).then((result) => { if (alive) { setDetail(result); setError(''); } }).catch((exc) => { if (alive) setError(exc.message); });
    return () => { alive = false; };
  }, [experimentId, workspace]);
  useEffect(() => { setTab('comparison'); setSlice('all'); setDetail(null); }, [experimentId]);
  const experiment = detail?.id === experimentId ? detail : current;
  const runAction = async (action: string) => {
    if (!experiment) return;
    setBusy(true);
    try {
      const result = await api<Report>(`/experiments/${experiment.id}/${action}`, {});
      await refresh();
      notify(action === 'publish' ? strings.s039 : `${action === 'retry' ? strings.s040 : strings.s041}.`);
      if (action === 'publish') navigate('reports', result.id);
    } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  };
  if (!experiment) return <><PageHead title={strings.s042} description={t("Bring a benchmark and two model outputs. TOPPER connects the rest.")} action={<button className="button primary" onClick={() => navigate('new')}><Plus size={18} />{t("New experiment")}</button>} /><Empty title={strings.s043} action={<button className="button primary" onClick={() => navigate('datasets')}>{t("Import a dataset")}</button>}>{strings.s044}</Empty></>;
  const metrics = Object.entries(experiment.results.metrics || {});
  const checks = experiment.decision.checks;
  const passCount = checks.filter((check) => check.status === 'PASS').length;
  const cases = detail?.cases?.filter((item) => (slice === 'all' || item.tags.includes(slice)) && `${item.id} ${item.input} ${item.reference}`.toLowerCase().includes(query.toLowerCase())) || [];
  const human = detail?.human;
  const hasMeasuredResults = metrics.some(([, metric]) => metric.status === 'complete');
  const sliceMetric = experiment.manifest.gates.quality_metric;
  const sliceMetricName = workspace.capabilities[sliceMetric]?.name || sliceMetric;
  const sliceMetricScale = sliceMetric === 'bleu' ? 100 : 1;
  const tabs = [['comparison', strings.s045], ['cases', strings.s046], ['records', strings.s047], ['human', strings.s048], ['gates', strings.s049], ['run', strings.s050]];
  return <>
    <PageHead title={strings.s051} description={t("Compare performance. Find the regressions. Follow the evidence.")} action={<button className="button primary" onClick={() => navigate('new')}><Plus size={18} />{t("New experiment")}</button>} />
    {error && <Notice kind="warning">{error}</Notice>}
    <section className="experiment-banner"><div className="experiment-title"><span className="experiment-icon"><FlaskMark /></span><div><h2>{experiment.name}</h2><p>{experiment.manifest.dataset.name}<span>·</span>{strings.s052}{date(experiment.created_at)}<span>·</span><Badge value={experiment.status} /></p></div></div><select aria-label={strings.s053} value={experiment.id} onChange={(event) => navigate('overview', event.target.value)}>{workspace.experiments.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></section>
    {experiment.manifest.dataset.synthetic && <div className="synthetic-note"><FlaskMark />{strings.s054}</div>}
    <div className="experiment-tabs" role="tablist" aria-label={strings.s055}>
      {tabs.map(([id, label], index) => <button id={`tab-${id}`} role="tab" aria-controls="experiment-panel" aria-selected={tab === id} tabIndex={tab === id ? 0 : -1} key={id} onClick={() => setTab(id)} onKeyDown={(event) => {
        const targetIndex = event.key === 'ArrowRight' ? (index + 1) % tabs.length : event.key === 'ArrowLeft' ? (index + tabs.length - 1) % tabs.length : event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : null;
        if (targetIndex === null) return;
        event.preventDefault();
        setTab(tabs[targetIndex][0]);
        document.getElementById(`tab-${tabs[targetIndex][0]}`)?.focus();
      }} className={tab === id ? 'selected' : ''}>{label}{id === 'cases' && <span>{experiment.case_count}</span>}</button>)}
    </div>
    <div id="experiment-panel" role="tabpanel" aria-labelledby={`tab-${tab}`} tabIndex={0}>
    {tab === 'comparison' && <div className="comparison-layout"><div className="comparison-main"><div className="model-pair"><div><span className="model-dot baseline" /><span>{strings.s056}</span><strong>{experiment.manifest.baseline.name}</strong><small>{experiment.manifest.baseline.revision}</small></div><span className="versus">{strings.s057}</span><div><span className="model-dot candidate" /><span>{strings.s058}</span><strong>{experiment.manifest.candidate.name}</strong><small>{experiment.manifest.candidate.revision}</small></div></div>
      <div className="panel">
        <SectionHead title={strings.s059} action={<span className="table-caption">{experiment.results.coverage?.matched || 0} / {experiment.case_count} {t("matched cases")}</span>}>{strings.s060}</SectionHead>
        {metrics.length ? <>
          <p className="scroll-hint">{strings.s061}</p>
          <div className="table-scroll" tabIndex={0} role="region" aria-label={strings.s062}>
            <table className="metric-table"><thead><tr><th>{strings.s063}</th><th>{strings.s056}</th><th>{strings.s058}</th><th>{strings.s064}</th><th>{strings.s065}</th></tr></thead>
              <tbody>{metrics.map(([key, metric]) => <tr key={key}>
                <td><button className="metric-name" onClick={() => setTab('records')}>{metric.name}<ArrowUpRight size={13} /></button><small>{metric.scale || metric.reason}{metric.signature && <span title={metric.signature}> {strings.s066}</span>}</small><small>{metric.level} · {metric.direction === 'lower' ? strings.s067 : strings.s068}{metric.count !== undefined && strings.s069(metric.count)}</small>{metric.status !== 'complete' && <Badge value={metric.status || 'missing'} />}</td>
                <td>{score(metric.baseline, key === 'bleu' ? 2 : 3)}</td>
                <td className="candidate-value">{score(metric.candidate, key === 'bleu' ? 2 : 3)}</td>
                <td><span className={metric.delta === undefined ? '' : metric.delta >= 0 ? 'positive' : 'negative'}>{delta(metric.delta, key === 'bleu' ? 2 : 3)}</span></td>
                <td className="ci">{metric.ci ? strings.s070(score(metric.ci[0], 3), score(metric.ci[1], 3)) : t('Unavailable')}</td>
              </tr>)}</tbody>
            </table>
          </div>
        </> : ['running', 'queued'].includes(experiment.status) ? <div className="inline-progress"><Loading text={experiment.job.stage} /><progress max="100" value={experiment.job.progress} /><span>{experiment.job.progress}{strings.s071}</span></div> : <Empty title={strings.s072}>{strings.s073}{experiment.status}{strings.s074}</Empty>}
        <div className="panel-foot"><span><span className="status-dot" />{hasMeasuredResults ? strings.s075 : strings.s076(experiment.status)}</span><span>{hasMeasuredResults ? strings.s077(experiment.manifest.dataset.task === 'text-to-image' ? 'Metric-specific paired uncertainty' : '250 paired bootstrap resamples', experiment.manifest.seed) : strings.s078}</span></div>
      </div>
      <div className="panel slices-panel">
        <SectionHead title={strings.s079} action={<span className="table-caption">{sliceMetricName} {t("delta")}</span>}>{strings.s080}</SectionHead>
        {experiment.results.slices?.length ? <div className="slice-list">{experiment.results.slices.map((section) => {
          const value = section.metrics[sliceMetric]?.delta;
          return <button className="slice-row" key={section.name} onClick={() => { setSlice(section.name); setTab('cases'); }}>
            <span>{section.name}<small>{section.count} {strings.s081}{experiment.manifest.gates.protected_slices.includes(section.name) && strings.s082}</small></span>
            <span className="slice-bar-track"><span className={value !== undefined && value < 0 ? 'negative-bar' : ''} style={{ width: `${Math.min(100, Math.abs(value || 0) * 100 / sliceMetricScale)}%` }} /></span>
            <strong className={(value || 0) >= 0 ? 'positive' : 'negative'}>{delta(value)}</strong><ArrowUpRight size={16} />
          </button>;
        })}</div> : <Empty title={strings.s083}>{strings.s084}</Empty>}
        <div className="panel-foot">{strings.s085}</div>
      </div>
    </div><aside className="decision-rail"><div className="decision-panel"><ShieldCheck size={27} /><h2>{strings.s086}</h2><div className={`decision-verdict ${experiment.decision.verdict === 'PASS' ? 'positive' : ''}`}>{experiment.decision.verdict === 'PASS' ? strings.s087 : experiment.decision.verdict === 'FAIL' ? strings.s089 : strings.s090}</div><p>{passCount} {strings.s091}{checks.length} {strings.s092}{experiment.decision.verdict === 'FAIL' ? strings.s093 : strings.s094}</p><div className="readiness-track"><span style={{ width: `${passCount / checks.length * 100}%` }} /></div><div className="compact-checks">{checks.filter((check) => check.status === 'FAIL').slice(0, 3).map((check) => <div key={check.name}><WarningCircle size={18} /><span><strong>{check.name}</strong><small>{check.detail}</small></span></div>)}{!checks.some((check) => check.status === 'FAIL') && <div><CheckCircle size={18} />{strings.s095}</div>}</div><button className="button full" onClick={() => setTab('gates')}>{strings.s096}<ArrowUpRight size={17} /></button></div><div className="review-nudge"><UsersMark /><h3>{strings.s097}</h3><p>{human?.submitted || 0} {strings.s098}</p><button className="text-button" onClick={() => navigate('review')}>{strings.s099}<ArrowUpRight size={16} /></button></div><div className="passport-summary"><h3>{strings.s100}</h3><p>{strings.s101}</p><code>{experiment.manifest.checksum.slice(0, 24)}…</code><button className="text-button" onClick={() => api(`/experiments/${experiment.id}/manifest`).then((value) => downloadJson(`topper-manifest-${experiment.id.slice(0, 8)}.json`, value)).catch((exc) => setError(exc.message))}><DownloadSimple size={16} />{strings.s102}</button></div></aside></div>}
    {tab === 'cases' && <><SectionHead title={strings.s103} action={<span className="table-caption">{cases.length} {t("cases in view")}</span>}>{strings.s104}</SectionHead><div className="filter-bar"><input aria-label={strings.s105} placeholder={strings.s106} value={query} onChange={(event) => setQuery(event.target.value)} /><select aria-label={strings.s107} value={slice} onChange={(event) => setSlice(event.target.value)}><option value="all">{strings.s108}</option>{experiment.results.slices?.map((section) => <option key={section.name}>{section.name}</option>)}</select></div>{!detail ? <Loading /> : cases.length ? <div className="case-list">{cases.map((item) => <details key={item.id} className="case-item"><summary><span><strong>{item.id}</strong><span>{item.input.slice(0, 100)}{item.input.length > 100 && '…'}</span></span><div>{item.tags.slice(0, 2).map((tag) => <span className="tag" key={tag}>{tag}</span>)}<ArrowDown size={16} /></div></summary><div className="case-content"><div className="case-source"><h4>{strings.s109}</h4><p>{item.input}</p><h4>{strings.s110}</h4><p>{item.reference}</p>{item.reference_artifacts?.map(id => <ArtifactImage key={id} id={id} label={`Reference image for ${item.id}`} />)}</div><div className="output-pair"><div><h4><span className="model-dot baseline" />{strings.s056}</h4>{item.baseline_artifact ? <ArtifactImage id={item.baseline_artifact} label={`Baseline image for ${item.id}`} /> : <p>{item.baseline || <em>{strings.s111}</em>}</p>}</div><div><h4><span className="model-dot candidate" />{strings.s058}</h4>{item.candidate_artifact ? <ArtifactImage id={item.candidate_artifact} label={`Candidate image for ${item.id}`} /> : <p>{item.candidate || <em>{strings.s111}</em>}</p>}</div></div><FailureForm experiment={experiment} caseId={item.id} onSaved={async () => { await refresh(); notify(t('Failure label saved to the evidence ledger.')); }} />{detail.failures?.filter((failure) => failure.case_id === item.id).map((failure) => <div className="failure-row" key={failure.id}><Badge value={failure.severity} /><span>{failure.category}: {failure.evidence}</span>{failure.resolved ? <small>{strings.s112}</small> : <button className="text-button" onClick={() => api(`/failures/${failure.id}/resolve`, {}).then(refresh).catch((exc) => setError(exc.message))}>{strings.s113}</button>}</div>)}</div></details>)}</div> : <Empty title={strings.s114}>{strings.s115}</Empty>}</>}
    {tab === 'human' && <><StudyControls experiment={experiment} refresh={refresh} /><SectionHead title={strings.s116} action={<button className="button" onClick={() => navigate('review')}><Eye size={18} />{t("Open blinded review")}</button>}>{strings.s117}</SectionHead><div className="human-summary"><div><strong>{human?.submitted || 0}</strong>{strings.s118}</div><div><strong>{human?.reviewers || 0}</strong>{strings.s119}</div><div><strong>{human?.cases || 0}</strong>{strings.s120}</div><div><strong>{human?.pairwise_agreement == null ? '—' : `${(human.pairwise_agreement * 100).toFixed(0)}%`}</strong>{strings.s121}</div></div><div className="panel"><SectionHead title={strings.s122} />{human?.submitted ? <div className="vote-list">{Object.entries(human.votes).map(([key, count]) => <div key={key}><span>{key === 'baseline' ? experiment.manifest.baseline.name : key === 'candidate' ? experiment.manifest.candidate.name : key.replaceAll('_', ' ')}</span><strong>{count}</strong></div>)}</div> : <Empty title={strings.s123}>{strings.s124}</Empty>}</div><Notice>{human?.sampling || strings.s125} {strings.s126}{Object.entries(human?.criterion_exact_agreement || {}).map(([key, value]) => `${key} ${value == null ? strings.s127 : `${(value * 100).toFixed(0)}%`}`).join(' · ')}{human?.disagreements.length ? strings.s128(human.disagreements.join(', ')) : ''}</Notice></>}
    {tab === 'gates' && <><SectionHead title={strings.s129} action={<Badge value={experiment.decision.verdict} />}>{strings.s130}</SectionHead><GateChecks decision={experiment.decision} /><QualityExceptions experiment={experiment} refresh={refresh} /><GateSandbox experiment={experiment} /><SectionHead title={strings.s131} /><ul className="limitations">{experiment.decision.limitations.map((item) => <li key={item}>{item}</li>)}</ul></>}
    {tab === 'run' && <><SectionHead title={strings.s132} action={<Badge value={experiment.status} />}>{strings.s133}</SectionHead><div className="run-grid"><div className="panel"><div className="run-status"><strong>{experiment.job.stage}</strong><span>{experiment.job.progress}%</span></div><progress max="100" value={experiment.job.progress} /><p>{strings.s134}{experiment.job.attempts} {strings.s135}</p><button className="text-button" onClick={() => navigate('operations')}>{strings.s136}<ArrowUpRight size={16} /></button>{experiment.job.error && <Notice kind="warning">{experiment.job.error}</Notice>}<div className="log-lines">{experiment.job.logs.map((line, index) => <div key={index}><span>{String(index + 1).padStart(2, '0')}</span>{line}</div>)}</div>{['queued', 'running'].includes(experiment.status) ? <button className="button" disabled={busy} onClick={() => runAction('cancel')}>{strings.s137}</button> : ['failed', 'cancelled'].includes(experiment.status) ? <button className="button" disabled={busy} onClick={() => runAction('retry')}>{strings.s138}</button> : <Notice kind="success">{strings.s139}</Notice>}</div><div className="panel"><h3>{strings.s140}</h3><dl className="passport-list"><dt>{strings.s141}</dt><dd><code>{experiment.manifest.checksum}</code></dd><dt>{strings.s142}</dt><dd><code>{experiment.manifest.dataset.checksum}</code></dd><dt>{strings.s143}</dt><dd><pre>{JSON.stringify(experiment.results.environment || {}, null, 2)}</pre></dd><dt>{strings.s144}</dt><dd>{experiment.manifest.output_source === 'generate' ? strings.s145 : strings.s146}</dd></dl></div></div></>}
    {tab === 'records' && <EvidenceRecords key={experiment.id} experiment={experiment} />}
    </div><div className="publish-bar"><div><FileText size={22} /><div><strong>{strings.s147}</strong><small>{strings.s148}</small></div></div><button className="button" disabled={busy || experiment.status !== 'complete'} onClick={() => runAction('publish')}>{busy ? t('Saving…') : strings.s149}<ArrowUpRight size={17} /></button></div>
  </>;
};

const FlaskMark = () => {
  const { strings, copy, t, locale } = useI18n();
return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><path d="M8 3h8M10 3v7l-5 8a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-8V3M8 15h8" /></svg>; };
const UsersMark = () => {
  const { strings, copy, t, locale } = useI18n();
return <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><circle cx="9" cy="8" r="3" /><path d="M3 20v-3a6 6 0 0 1 12 0v3M16 5a3 3 0 0 1 0 6M18 14a5 5 0 0 1 3 5" /></svg>; };

const GateChecks = ({ decision }: { decision: Decision }) => {
  const { strings, copy, t, locale } = useI18n();
return <div className="gate-checks">{decision.checks.map((check) => <div key={check.name}>{check.status === 'PASS' ? <CheckCircle size={22} className="positive" /> : <XCircle size={22} className="negative" />}<div><strong>{check.name}</strong><p>{check.detail}</p></div><Badge value={check.status} /></div>)}</div>; };

const GateSandbox = ({ experiment }: { experiment: Experiment }) => {
  const { strings, copy, t, locale } = useI18n();

  const [policy, setPolicy] = useState<Gates>(experiment.manifest.gates);
  const [preview, setPreview] = useState<Decision | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  return <div className="panel sandbox"><SectionHead title={strings.s150}>{strings.s151}</SectionHead><form onSubmit={async (event) => { event.preventDefault(); setBusy(true); setError(''); try { setPreview(await api<Decision>(`/experiments/${experiment.id}/gate-preview`, policy)); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><div className="form-grid"><label>{strings.s152}<input type="number" min="2" max="2000" value={policy.min_cases} onChange={(event) => setPolicy({ ...policy, min_cases: Number(event.target.value) })} /></label><label>{strings.s153}<input type="number" step="0.001" value={policy.min_delta} onChange={(event) => setPolicy({ ...policy, min_delta: Number(event.target.value) })} /></label><label>{strings.s119}<input type="number" min="0" value={policy.min_reviewers} onChange={(event) => setPolicy({ ...policy, min_reviewers: Number(event.target.value) })} /></label><label>{strings.s154}<input type="number" min="0" value={policy.min_review_cases} onChange={(event) => setPolicy({ ...policy, min_review_cases: Number(event.target.value) })} /></label></div><button className="button" disabled={busy}>{busy ? t('Checking…') : strings.s155}</button></form>{error && <Notice kind="warning">{error}</Notice>}{preview && <><Notice>{strings.s156}{preview.verdict}{strings.s157}</Notice><GateChecks decision={preview} /></>}</div>;
};

const FailureForm = ({ experiment, caseId, onSaved }: { experiment: Experiment; caseId: string; onSaved: () => Promise<void> }) => {
  const { strings, copy, t, locale } = useI18n();

  const [open, setOpen] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  if (!open) return <button className="text-button" onClick={() => setOpen(true)}><Plus size={16} />{strings.s158}</button>;
  return <form className="failure-form" onSubmit={async (event) => { event.preventDefault(); setBusy(true); const data = new FormData(event.currentTarget); try { await api(`/experiments/${experiment.id}/failures`, { case_id: caseId, category: data.get('category'), severity: data.get('severity'), evidence: data.get('evidence') }); await onSaved(); setOpen(false); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><div className="form-grid"><label>{strings.s159}<select name="category">{['hallucination', 'omission', 'bias', 'unsafe', 'format', 'other'].map((item) => <option key={item}>{item}</option>)}</select></label><label>{strings.s160}<select name="severity">{['low', 'medium', 'high', 'critical'].map((item) => <option key={item}>{item}</option>)}</select></label></div><label>{strings.s012}<textarea name="evidence" minLength={5} required placeholder={strings.s161} /></label>{error && <Notice kind="warning">{error}</Notice>}<div className="form-actions"><button className="button primary" disabled={busy}>{strings.s162}</button><button type="button" className="button" onClick={() => setOpen(false)}>{strings.s163}</button></div></form>;
};
