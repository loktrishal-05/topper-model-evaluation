'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { ArrowUpRight, DownloadSimple, FileText, Plus, UploadSimple, CheckCircle, LockKey } from '@phosphor-icons/react';
import { api, date, delta, downloadJson } from '@/lib/api';
import type { Case, Dataset, Experiment, Report } from '@/lib/types';
import type { Shared } from './workbench';
import { Badge, Empty, Notice, PageHead, SectionHead } from './ui';

const SAMPLE = [
  { id: 'example-1', input: strings.s380, reference: strings.s381, baseline: strings.s382, candidate: strings.s381, tags: ['public-services'] },
  { id: 'example-2', input: strings.s383, reference: strings.s384, baseline: strings.s385, candidate: strings.s384, tags: ['science', 'safety'] },
];

export const Experiments = ({ workspace, navigate }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [filter, setFilter] = useState('all');
  const items = workspace.experiments.filter((item) => filter === 'all' || item.status === filter);
  return <><PageHead title={strings.s352} description={t("Frozen comparisons. Traceable results. No moving goalposts.")} action={<button className="button primary" onClick={() => navigate('new')}><Plus size={18} />{t("New experiment")}</button>} /><div className="filter-tabs">{['all', 'complete', 'running', 'queued', 'failed', 'cancelled'].map((item) => <button key={item} onClick={() => setFilter(item)} className={filter === item ? 'selected' : ''}>{item[0].toUpperCase() + item.slice(1)}</button>)}</div>{items.length ? <div className="panel table-scroll"><table><thead><tr><th>{strings.s304}</th><th>{strings.s305}</th><th>{strings.s386}</th><th>{strings.s387}</th><th>{strings.s388}</th><th>{strings.s389}</th></tr></thead><tbody>{items.map((item) => {
    const metric = item.results.metrics?.[item.manifest.gates.quality_metric];
    return <tr key={item.id}><td><button className="table-link" onClick={() => navigate('overview', item.id)}>{item.name}<ArrowUpRight size={15} /></button><small>{item.manifest.baseline.name} → {item.manifest.candidate.name}</small></td><td><Badge value={item.status} /></td><td><Badge value={item.decision.verdict} /></td><td>{item.case_count}</td><td className={metric?.delta === undefined ? '' : metric.delta >= 0 ? 'positive' : 'negative'}>{delta(metric?.delta)}<small>{metric?.name || item.manifest.gates.quality_metric}</small></td><td>{date(item.created_at)}</td></tr>;
  })}</tbody></table></div> : <Empty title={strings.s390}>{strings.s391}</Empty>}</>;
};

export const Datasets = ({ workspace, refresh, notify }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [isImporting, setIsImporting] = useState(false);
  const [detail, setDetail] = useState<(Dataset & { cases: Case[] }) | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<Record<string, unknown>[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const chooseFile = async (selected: File | null) => {
    setFile(selected); setPreview([]); setError('');
    if (!selected) return;
    if (selected.size > 8 * 1024 * 1024) { setError(strings.s392); setFile(null); return; }
    if (selected.name.toLowerCase().endsWith('.csv')) return;
    try {
      const text = await selected.text();
      const parsed = selected.name.toLowerCase().endsWith('.jsonl') ? text.split(/\r?\n/).filter((line) => line.trim()).map((line) => JSON.parse(line)) : JSON.parse(text);
      const rows = Array.isArray(parsed) ? parsed : parsed.cases;
      if (!Array.isArray(rows)) throw new Error(strings.s393);
      setPreview(rows.slice(0, 3));
    } catch (exc) { setError(strings.s394((exc as Error).message)); }
  };
  return <><PageHead title={strings.s395} description={t("Versioned datasets with transparent health checks and immutable content.")} action={<button className="button primary" onClick={() => { setIsImporting(!isImporting); setDetail(null); setError(''); }}><UploadSimple size={18} />{isImporting ? t('Close import') : t('Import dataset')}</button>} />{error && <Notice kind="warning">{error}</Notice>}
    {isImporting && <div className="panel import-panel"><SectionHead title={strings.s396} action={<button className="text-button" onClick={() => downloadJson('topper-dataset-example.json', SAMPLE)}><DownloadSimple size={16} />{t("Example schema")}</button>}>{strings.s397}</SectionHead><form onSubmit={async (event) => { event.preventDefault(); if (!file) { setError(t('Choose a dataset file first.')); return; } setBusy(true); setError(''); const data = new FormData(event.currentTarget); data.set('file', file); try { await api('/datasets/import', data); await refresh(); notify(t('Dataset imported as an immutable version.')); setIsImporting(false); setFile(null); setPreview([]); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><div className="form-grid"><label>{strings.s398}<input name="name" minLength={2} maxLength={150} required placeholder={strings.s399} /></label><label>{strings.s400}<select name="task"><option value="summarization">{strings.s401}</option><option value="translation">{strings.s402}</option><option value="text-to-image">{strings.s403}</option></select></label></div><label className="upload-zone"><UploadSimple size={30} /><strong>{file?.name || strings.s404}</strong><span>{strings.s405}</span><input type="file" accept=".json,.jsonl,.csv" aria-label={strings.s406} onChange={(event) => chooseFile(event.target.files?.[0] || null)} /></label><p className="small-note">{strings.s407}</p>{preview.length > 0 && <div className="import-preview"><h3>{strings.s408}{preview.length} {strings.s081}</h3>{preview.map((row, index) => <div key={index}><code>{String(row.id || strings.s409)}</code><p>{String(row.input || strings.s410)}</p><small>{strings.s411}{String(row.reference || strings.s412)}</small></div>)}</div>}<button className="button primary" disabled={busy || !file}>{busy ? strings.s413 : strings.s414}</button></form></div>}
    {workspace.datasets.length ? <div className="dataset-list">{workspace.datasets.map((item) => <button className={`dataset-row ${detail?.id === item.id ? 'selected' : ''}`} key={item.id} onClick={() => api<Dataset & { cases: Case[] }>(`/datasets/${item.id}`).then(setDetail).catch((exc) => setError(exc.message))}><div><h3>{item.name}</h3><p>{item.task} {strings.s415}{item.version}{item.synthetic && strings.s416}</p></div><div><strong>{item.health.count}</strong><small>{strings.s081}</small></div><div><strong>{Object.keys(item.health.slices).length}</strong><small>{strings.s417}</small></div><div><Badge value={item.health.warnings.length ? `${item.health.warnings.length} warnings` : 'Health checked'} /></div><ArrowUpRight size={20} /></button>)}</div> : !isImporting && <Empty title={strings.s418}>{strings.s419}</Empty>}
    {detail && <div className="panel dataset-detail"><SectionHead title={strings.s420(detail.name, detail.version)} action={<button className="text-button" onClick={() => downloadJson(`${detail.name}-v${detail.version}.json`, { name: detail.name, task: detail.task, synthetic: detail.synthetic, reference_collection: detail.health.reference_collection, cases: detail.cases })}><DownloadSimple size={17} />{t("Export dataset")}</button>}>{strings.s421}<code>{detail.checksum}</code></SectionHead>{detail.health.warnings.map((warning) => <Notice key={warning} kind="warning">{warning}</Notice>)}<div className="tags">{Object.entries(detail.health.slices).map(([tag, count]) => <span className="tag" key={tag}>{tag} · {count}</span>)}</div><div className="table-scroll"><table><thead><tr><th>{strings.s260}</th><th>{strings.s109}</th><th>{strings.s110}</th><th>{strings.s422}</th></tr></thead><tbody>{detail.cases.slice(0, 20).map((item) => <tr key={item.id}><td><code>{item.id}</code></td><td>{item.input}</td><td>{detail.task === 'text-to-image' ? strings.s423(item.reference_artifacts?.length || 0) : item.reference}</td><td>{(detail.task === 'text-to-image' ? item.baseline_artifact && item.candidate_artifact : item.baseline != null && item.candidate != null) ? strings.s424 : strings.s425}</td></tr>)}</tbody></table></div>{detail.cases.length > 20 && <p className="small-note">{strings.s426}</p>}</div>}
  </>;
};

export const Models = ({ workspace, refresh, notify }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  return <><PageHead title={strings.s354} description={t("Model identity is more than a name. Pin the revision and generation settings.")} action={<button className="button primary" onClick={() => setOpen(!open)}><Plus size={18} />{open ? t('Close registration') : t('Register version')}</button>} />{error && <Notice kind="warning">{error}</Notice>}{open && <div className="panel"><SectionHead title={strings.s427} /><form onSubmit={async (event) => { event.preventDefault(); const data = new FormData(event.currentTarget); setBusy(true); setError(''); try { const config = JSON.parse(String(data.get('config') || '{}')); await api('/models', { name: data.get('name'), provider: data.get('provider'), revision: data.get('revision'), config }); await refresh(); notify(t('Model version registered.')); setOpen(false); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><div className="form-grid"><label>{strings.s428}<input name="name" required minLength={2} placeholder={strings.s429} /></label><label>{strings.s430}<select name="provider"><option value="Imported">{strings.s431}</option><option value="huggingface-text">{strings.s432}</option><option value="huggingface-image">{strings.s433}</option></select></label><label>{strings.s434}<input name="revision" required placeholder={strings.s435} /></label></div><label>{strings.s436}<textarea name="config" className="code-input" defaultValue={'{\n  "temperature": 0,\n  "max_tokens": 256\n}'} /></label><p className="small-note">{strings.s437}</p><button className="button primary" disabled={busy}>{busy ? t('Registering…') : strings.s438}</button></form></div>}{workspace.models.length ? <div className="panel table-scroll"><table><thead><tr><th>{strings.s439}</th><th>{strings.s430}</th><th>{strings.s440}</th><th>{strings.s441}</th></tr></thead><tbody>{workspace.models.map((item) => <tr key={item.id}><td><strong>{item.name}</strong></td><td>{item.provider}</td><td><code>{item.revision}</code></td><td><pre>{JSON.stringify(item.config, null, 2)}</pre></td></tr>)}</tbody></table></div> : <Empty title={strings.s442}>{strings.s443}</Empty>}<Notice>{strings.s444}</Notice></>;
};

export const NewExperiment = ({ workspace, refresh, navigate, notify }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [outputSource, setOutputSource] = useState('import');
  const [datasetId, setDatasetId] = useState(workspace.datasets[0]?.id || '');
  const [baselineId, setBaselineId] = useState(workspace.models[1]?.id || workspace.models[0]?.id || '');
  const [candidateId, setCandidateId] = useState(workspace.models[0]?.id || '');
  const [metrics, setMetrics] = useState(['bleu', 'rouge1', 'rouge2', 'rougeL']);
  const [baselineFile, setBaselineFile] = useState<File | null>(null);
  const [candidateFile, setCandidateFile] = useState<File | null>(null);
  const [protectedSlices, setProtectedSlices] = useState<string[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const dataset = workspace.datasets.find((item) => item.id === datasetId);
  const imageTask = dataset?.task === 'text-to-image';
  useEffect(() => { setMetrics(imageTask ? ['clipscore', 'inception', 'fid'] : ['bleu', 'rouge1', 'rouge2', 'rougeL']); }, [imageTask]);
  const parseOutputs = async (file: File | null) => {
    if (!file) return undefined;
    if (file.size > 8 * 1024 * 1024) throw new Error(strings.s445);
    const text = await file.text();
    const rows = file.name.endsWith('.jsonl') ? text.split(/\r?\n/).filter((line) => line.trim()).map((line) => JSON.parse(line)) : JSON.parse(text);
    if (!Array.isArray(rows)) throw new Error(strings.s446);
    return rows;
  };
  return <><PageHead title={strings.s447} description={t("Decide what counts as success before you see the results.")} action={<button className="button" onClick={() => navigate('experiments')}>{t("Back to experiments")}</button>} />{!workspace.datasets.length || workspace.models.length < 2 ? <Empty title={strings.s448} action={<div className="form-actions"><button className="button" onClick={() => navigate('datasets')}>{t("Import dataset")}</button><button className="button" onClick={() => navigate('models')}>{t("Register models")}</button></div>}>{strings.s449}</Empty> : <form className="experiment-form" onSubmit={async (event) => { event.preventDefault(); setBusy(true); setError(''); const data = new FormData(event.currentTarget); try { const result = await api<Experiment>('/experiments', { name: data.get('name'), dataset_id: datasetId, baseline_id: baselineId, candidate_id: candidateId, metrics, output_source: outputSource, seed: Number(data.get('seed')), gates: { min_cases: Number(data.get('min_cases')), quality_metric: data.get('quality_metric'), min_delta: Number(data.get('min_delta')), min_reviewers: Number(data.get('min_reviewers')), min_review_cases: Number(data.get('min_review_cases')), require_ci: data.get('require_ci') === 'on', protected_slices: protectedSlices }, baseline_outputs: outputSource === 'import' ? await parseOutputs(baselineFile) : undefined, candidate_outputs: outputSource === 'import' ? await parseOutputs(candidateFile) : undefined }); await refresh(); notify(t('Manifest frozen. Evaluation queued.')); navigate('overview', result.id); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}>
    <div className="panel"><SectionHead title={strings.s450} /><label>{strings.s451}<select value={outputSource} onChange={event => setOutputSource(event.target.value)}><option value="import">{strings.s452}</option><option value="generate">{strings.s453}</option></select></label><label>{strings.s454}<input name="name" placeholder={strings.s455} required minLength={2} maxLength={150} /></label><div className="form-grid"><label>{strings.s456}<select value={datasetId} onChange={(event) => { setDatasetId(event.target.value); setProtectedSlices([]); }}>{workspace.datasets.map((item) => <option value={item.id} key={item.id}>{item.name} {strings.s457}{item.version} · {item.health.count} {strings.s081}</option>)}</select></label><label>{strings.s458}<input type="number" name="seed" min="0" max="2147483647" defaultValue="42" required /></label><label>{strings.s459}<select value={baselineId} onChange={(event) => setBaselineId(event.target.value)}>{workspace.models.map((item) => <option key={item.id} value={item.id}>{item.name} @ {item.revision}</option>)}</select></label><label>{strings.s460}<select value={candidateId} onChange={(event) => setCandidateId(event.target.value)}>{workspace.models.map((item) => <option key={item.id} value={item.id}>{item.name} @ {item.revision}</option>)}</select></label><label>{strings.s461}<input type="file" disabled={outputSource === "generate"} accept=".json,.jsonl" onChange={(event) => setBaselineFile(event.target.files?.[0] || null)} /></label><label>{strings.s462}<input type="file" disabled={outputSource === "generate"} accept=".json,.jsonl" onChange={(event) => setCandidateFile(event.target.files?.[0] || null)} /></label></div><p className="small-note">{strings.s463}{`{"id":"case-1","output":"text"}`}{strings.s464}</p>{dataset?.health.warnings.map((warning) => <Notice key={warning} kind="warning">{warning}</Notice>)}</div>
    <div className="panel"><SectionHead title={strings.s465}>{strings.s466}</SectionHead><div className="metric-options">{(imageTask ? ['clipscore', 'inception', 'fid'] : ['bleu', 'rouge1', 'rouge2', 'rougeL', 'bertscore']).map((key) => <label className="check-option" key={key}><input type="checkbox" checked={metrics.includes(key)} onChange={(event) => setMetrics(event.target.checked ? [...metrics, key] : metrics.filter((item) => item !== key))} /><span><strong>{workspace.capabilities[key].name}</strong><small>{workspace.capabilities[key].available ? `${workspace.capabilities[key].level} · ${workspace.capabilities[key].scale}` : strings.s467}</small></span></label>)}</div></div>
    <div className="panel"><SectionHead title={strings.s468}>{strings.s469}</SectionHead><div className="form-grid"><label>{strings.s470}<select key={metrics.join()} name="quality_metric" defaultValue={imageTask ? "clipscore" : metrics.includes("rougeL") ? "rougeL" : metrics[0]}>{metrics.map((key) => <option key={key} value={key}>{workspace.capabilities[key].name}</option>)}</select></label><label>{strings.s471}<input type="number" name="min_delta" step="0.001" defaultValue="0.02" min="-100" max="100" required /></label><label>{strings.s472}<input type="number" name="min_cases" defaultValue="30" min="2" max="2000" required /></label><label>{strings.s119}<input type="number" name="min_reviewers" defaultValue="2" min="0" max="100" required /></label><label>{strings.s473}<input type="number" name="min_review_cases" defaultValue="5" min="0" max="2000" required /></label></div><label className="check-option"><input type="checkbox" name="require_ci" defaultChecked /><span>{strings.s474}</span></label><h3>{strings.s475}</h3><div className="metric-options">{Object.keys(dataset?.health.slices || {}).map((tag) => <label className="check-option" key={tag}><input type="checkbox" checked={protectedSlices.includes(tag)} onChange={(event) => setProtectedSlices(event.target.checked ? [...protectedSlices, tag] : protectedSlices.filter((item) => item !== tag))} /><span>{tag}</span></label>)}</div><p className="small-note">{strings.s476}</p></div>{error && <Notice kind="warning">{error}</Notice>}<div className="form-actions"><button className="button primary" disabled={busy || !metrics.length || baselineId === candidateId}><LockKey size={18} />{busy ? strings.s477 : strings.s478}</button><span className="small-note">{strings.s479}</span></div>
  </form>}</>;
};

export const Reports = ({ workspace, navigate, notify }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [error, setError] = useState('');
  const exportReport = async (report: Report, type: 'html' | 'json' | 'pdf') => {
    try {
      // Preserve the server JSON bytes: JS re-serialization changes 1.0 to 1,
      // breaking the Python-canonical scientific snapshot hash.
      const response = await fetch(`/api/reports/${report.id}${type === 'json' ? '' : `/${type}`}`);
      if (!response.ok) throw new Error(strings.s480);
      const url = URL.createObjectURL(await response.blob());
      const anchor = document.createElement('a'); anchor.href = url; anchor.download = `topper-report-${report.id.slice(0, 8)}.${type}`; anchor.click(); URL.revokeObjectURL(url);
      notify(type === 'pdf' ? strings.s481 : type === 'html' ? strings.s482 : strings.s483);
    } catch (exc) { setError((exc as Error).message); }
  };
  return <><PageHead title={strings.s357} description={t("A point-in-time record, not a live view that changes after publication.")} />{error && <Notice kind="warning">{error}</Notice>}{workspace.reports.length ? <div className="report-list">{workspace.reports.map((report) => { const experiment = workspace.experiments.find((item) => item.id === report.experiment_id); return <div className="report-row" key={report.id}><FileText size={28} /><div><h3>{experiment?.name || strings.s484}</h3><p>{strings.s485}{date(report.created_at)} {strings.s486}{report.id.slice(0, 8)}</p><code>{report.checksum.slice(0, 32)}…</code></div><div className="report-actions"><button className="button" onClick={() => exportReport(report, 'html')}><DownloadSimple size={17} />{strings.s487}</button><button className="button" onClick={() => exportReport(report, 'pdf')}>{strings.s488}</button><button className="button" onClick={() => exportReport(report, 'json')}>{strings.s489}</button><button className="icon-button" title={strings.s490} onClick={() => navigate('overview', report.experiment_id)}><ArrowUpRight size={20} /></button></div></div>; })}</div> : <Empty title={strings.s491} action={<button className="button" onClick={() => navigate('overview')}>{t("Open latest experiment")}</button>}>{strings.s492}</Empty>}<Notice>{strings.s493}</Notice></>;
};

export const Activity = ({ workspace }: Shared) => {
  const { strings, copy, t, locale } = useI18n();
return <><PageHead title={strings.s494} description={t("An attributable trail of imports, judgments, evaluation runs, and publications.")} />{workspace.audit.length ? <div className="activity-list">{workspace.audit.map((item) => <div className="activity-row" key={item.id}><span className="activity-mark"><CheckCircle size={18} /></span><div><strong>{item.action}</strong><p>{item.detail}</p><small>{item.actor}</small></div><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></div>)}</div> : <Empty title={strings.s495}>{strings.s496}</Empty>}</>; };

export const Settings = ({ workspace, refresh, notify, user }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [open, setOpen] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  return <><PageHead title={strings.s363} description={t("People, permissions, and the capabilities this installation actually has.")} /><div className="panel"><SectionHead title={strings.s497} action={!user.public_demo && <button className="button" onClick={() => setOpen(!open)}><Plus size={17} />{t("Add member")}</button>}>{strings.s498}</SectionHead><table><thead><tr><th>{strings.s499}</th><th>{strings.s500}</th><th>{strings.s501}</th></tr></thead><tbody>{workspace.members.map((member) => <tr key={member.id}><td>{member.name}</td><td>{member.email}</td><td><Badge value={member.role} /></td></tr>)}</tbody></table>{open && <form className="member-form" onSubmit={async (event) => { event.preventDefault(); setBusy(true); setError(''); const data = new FormData(event.currentTarget); try { await api('/members', Object.fromEntries(data)); await refresh(); notify(t('Workspace member added. Share the password securely.')); setOpen(false); } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); } }}><div className="form-grid"><label>{strings.s502}<input name="name" required minLength={2} /></label><label>{strings.s500}<input type="email" name="email" required /></label><label>{strings.s503}<input type="password" name="password" required minLength={12} autoComplete="new-password" /></label><label>{strings.s501}<select name="role"><option value="reviewer">{strings.s504}</option><option value="owner">{strings.s505}</option></select></label></div><button className="button primary" disabled={busy}>{strings.s506}</button></form>}{error && <Notice kind="warning">{error}</Notice>}</div><div className="panel"><SectionHead title={strings.s507}>{strings.s508}</SectionHead><div className="table-scroll"><table><thead><tr><th>{strings.s509}</th><th>{strings.s510}</th><th>{strings.s511}</th><th>{strings.s184}</th></tr></thead><tbody>{Object.entries(workspace.capabilities).map(([key, item]) => <tr key={key}><td><strong>{item.name}</strong></td><td><Badge value={item.available ? 'complete' : 'unavailable'} /></td><td>{item.level} · {item.direction} {strings.s512}</td><td>{item.available ? strings.s513(item.version, item.scale) : item.reason}</td></tr>)}</tbody></table></div></div><Notice kind="warning">{strings.s514}{workspace.demo_mode && strings.s515}</Notice></>;
};
