'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { DownloadSimple, UploadSimple } from '@phosphor-icons/react';
import { api, date } from '@/lib/api';
import type { Artifact } from '@/lib/types';
import type { Shared } from './workbench';
import { Empty, Loading, Notice, PageHead, SectionHead } from './ui';
import { ImageBenchmark } from './image-benchmark';

export const ArtifactVault = ({ workspace, notify, refresh, navigate }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [building, setBuilding] = useState(false);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [experimentId, setExperimentId] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const load = async (filter: string) => {
    const result = await api<{ artifacts: Artifact[] }>(`/artifacts${filter ? `?experiment_id=${encodeURIComponent(filter)}` : ''}`);
    setArtifacts(result.artifacts);
    setError('');
  };
  useEffect(() => {
    let active = true;
    setLoading(true);
    api<{ artifacts: Artifact[] }>(`/artifacts${experimentId ? `?experiment_id=${encodeURIComponent(experimentId)}` : ''}`)
      .then((result) => { if (active) { setArtifacts(result.artifacts); setError(''); } })
      .catch((exc) => { if (active) setError(exc.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [experimentId]);
  const download = async (artifact: Artifact) => {
    setBusy(true); setError('');
    try {
      const ticket = await api<{ url: string }>(`/artifacts/${artifact.id}/access`, {});
      const response = await fetch(ticket.url, { credentials: 'same-origin' });
      if (!response.ok) {
        const result = await response.json().catch(() => ({ detail: strings.s003 }));
        throw new Error(result.detail || strings.s003);
      }
      const url = URL.createObjectURL(await response.blob());
      const anchor = document.createElement('a');
      anchor.href = url; anchor.download = artifact.filename; anchor.click(); URL.revokeObjectURL(url);
      notify(strings.s004);
    } catch (exc) { setError((exc as Error).message); } finally { setBusy(false); }
  };
  return <>
    <PageHead title={strings.s005} description={t("Upload evidence, preserve its checksum, and download through authorized short-lived links.")} action={<button className="button" onClick={() => { setBuilding(value => !value); setExperimentId(''); }}>{building ? t('Close benchmark editor') : t('Build image benchmark')}</button>} />
    <Notice>{strings.s006}</Notice>
    {building && <ImageBenchmark artifacts={artifacts} onSaved={async () => { await refresh(); notify(t('Image benchmark saved. Register two model versions, then freeze an experiment.')); navigate('datasets'); }} />}
    {error && <Notice kind="warning">{error}</Notice>}
    <div className="panel"><SectionHead title={strings.s007}>{strings.s008}</SectionHead>
      <form onSubmit={async (event) => {
        event.preventDefault(); if (!file) return;
        setBusy(true); setError('');
        const form = event.currentTarget;
        const data = new FormData(form); data.set('file', file);
        if (!data.get('experiment_id')) data.delete('experiment_id');
        try { await api('/artifacts', data); await load(experimentId); await refresh(); setFile(null); form.reset(); notify(t('Private evidence stored with a verified SHA-256 checksum.')); }
        catch (exc) { setError((exc as Error).message); }
        finally { setBusy(false); }
      }}>
        <div className="form-grid"><label>{strings.s009}<select name="experiment_id"><option value="">{strings.s010}</option>{workspace.experiments.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></label>
          <label>{strings.s011}<select name="purpose"><option value="evidence">{strings.s012}</option><option value="dataset">{strings.s013}</option><option value="output">{strings.s014}</option><option value="reference-image">{strings.s015}</option><option value="generated-image">{strings.s016}</option></select></label>
        </div>
        <label className="upload-zone"><UploadSimple size={27} /><strong>{file?.name || strings.s017}</strong><input type="file" aria-label={strings.s018} accept=".png,.jpg,.jpeg,.webp,.json,.jsonl,.csv,.txt" onChange={(event) => { setError(''); const selected = event.target.files?.[0] || null; if (selected && selected.size > 8 * 1024 * 1024) { setFile(null); setError(t('Artifact exceeds 8 MB. Choose a smaller file.')); } else setFile(selected); }} /></label>
        <button className="button primary" disabled={busy || !file}><UploadSimple size={17} />{busy ? t('Working…') : strings.s019}</button>
      </form>
    </div>
    <SectionHead title={strings.s020} action={<span className="table-caption">{artifacts.length} {t("artifacts · latest 200")}</span>} />
    <div className="filter-bar artifact-filter"><select aria-label={strings.s021} value={experimentId} onChange={(event) => setExperimentId(event.target.value)}><option value="">{strings.s022}</option>{workspace.experiments.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></div>
    {artifacts.length > 0 && <p className="scroll-hint">{strings.s023}</p>}
    {loading ? <Loading /> : artifacts.length ? <div className="panel table-scroll" tabIndex={0} role="region" aria-label={strings.s024}><table><thead><tr><th>{strings.s025}</th><th>{strings.s026}</th><th>{strings.s027}</th><th>{strings.s028}</th><th>{strings.s029}</th><th>{strings.s030}</th></tr></thead><tbody>{artifacts.map((artifact) => <tr key={artifact.id}>
      <td><strong>{artifact.filename}</strong><small>{artifact.media_type} · {artifact.metadata_json.storage_backend}</small><details><summary>{strings.s031}</summary><code>{artifact.id}</code><button className="text-button" onClick={() => navigator.clipboard.writeText(artifact.id).then(() => notify(t('Artifact ID copied.'))).catch(() => setError(t('Clipboard access is unavailable. Select and copy the displayed artifact ID.')))}>{strings.s032}</button></details></td>
      <td>{artifact.metadata_json.purpose}</td><td>{(artifact.size_bytes / 1024).toFixed(1)} {strings.s033}{artifact.metadata_json.width && <small>{artifact.metadata_json.width} × {artifact.metadata_json.height} {strings.s034}</small>}</td>
      <td><code title={artifact.sha256}>{artifact.sha256.slice(0, 16)}…</code></td><td>{date(artifact.created_at)}</td><td><button className="button" disabled={busy} onClick={() => download(artifact)}><DownloadSimple size={16} />{strings.s035}</button></td>
    </tr>)}</tbody></table></div> : <Empty title={strings.s036}>{strings.s037}</Empty>}
  </>;
};
