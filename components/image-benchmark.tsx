'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useState } from 'react';
import { api } from '@/lib/api';
import type { Artifact } from '@/lib/types';
import { Notice, SectionHead } from './ui';

type Row = { key: number; id: string; input: string; baseline_artifact: string; candidate_artifact: string; reference_artifacts: string[]; tags: string };
const blank = (key: number): Row => ({ key, id: `image-${key}`, input: '', baseline_artifact: '', candidate_artifact: '', reference_artifacts: [], tags: '' });

export const ImageBenchmark = ({ artifacts, onSaved }: { artifacts: Artifact[]; onSaved: () => Promise<void> }) => {
  const { strings, copy, t, locale } = useI18n();

  const [rows, setRows] = useState<Row[]>([blank(1), blank(2)]);
  const [name, setName] = useState('');
  const [synthetic, setSynthetic] = useState(false);
  const [realImages, setRealImages] = useState(false);
  const [suitability, setSuitability] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const images = artifacts.filter(artifact => artifact.media_type.startsWith('image/'));
  const update = (key: number, change: Partial<Row>) => setRows(value => value.map(row => row.key === key ? { ...row, ...change } : row));
  const options = images.map(image => <option key={image.id} value={image.id}>{image.filename} · {image.id.slice(0, 8)}</option>);
  return <form className="panel" onSubmit={async event => {
    event.preventDefault(); setBusy(true); setError('');
    try {
      await api('/datasets', { name, task: 'text-to-image', synthetic, reference_collection: suitability.trim() ? { real_images: realImages, suitability } : undefined, cases: rows.map(({ key, tags, ...row }) => ({ ...row, baseline_artifact: row.baseline_artifact || null, candidate_artifact: row.candidate_artifact || null, tags: tags.split('|').map(tag => tag.trim()).filter(Boolean) })) });
      await onSaved();
    } catch (exc) { setError((exc as Error).message); }
    finally { setBusy(false); }
  }}>
    <SectionHead title={strings.s254}>{strings.s255}</SectionHead>
    <label>{strings.s256}<input value={name} onChange={event => setName(event.target.value)} minLength={2} maxLength={150} required /></label>
    <label className="check-option"><input type="checkbox" checked={synthetic} onChange={event => setSynthetic(event.target.checked)} /><span>{strings.s257}</span></label>
    {!images.length && <Notice>{strings.s258}</Notice>}
    {rows.map((row, index) => <fieldset className="image-case-fields" key={row.key}><legend>{strings.s259}{index + 1}</legend>
      <div className="form-grid"><label>{strings.s260}<input value={row.id} onChange={event => update(row.key, { id: event.target.value })} required maxLength={100} /></label><label>{strings.s261}<input value={row.tags} onChange={event => update(row.key, { tags: event.target.value })} placeholder={strings.s262} /></label></div>
      <label>{strings.s263}<textarea value={row.input} onChange={event => update(row.key, { input: event.target.value })} maxLength={20000} required /></label>
      <div className="form-grid"><label>{strings.s264}<select value={row.baseline_artifact} onChange={event => update(row.key, { baseline_artifact: event.target.value })}><option value="">{strings.s265}</option>{options}</select></label><label>{strings.s266}<select value={row.candidate_artifact} onChange={event => update(row.key, { candidate_artifact: event.target.value })}><option value="">{strings.s265}</option>{options}</select></label></div>
      <label>{strings.s267}<select multiple value={row.reference_artifacts} onChange={event => update(row.key, { reference_artifacts: Array.from(event.target.selectedOptions, option => option.value) })}>{options}</select></label>
      <button type="button" className="text-button" disabled={rows.length <= 2 || busy} onClick={() => setRows(value => value.filter(item => item.key !== row.key))}>{strings.s268}{index + 1}</button>
    </fieldset>)}
    <button type="button" className="button" disabled={busy || rows.length >= 200} onClick={() => setRows(value => [...value, blank(Math.max(...value.map(row => row.key)) + 1)])}>{strings.s269}</button>
    <SectionHead title={strings.s270}>{strings.s271}</SectionHead>
    <label className="check-option"><input type="checkbox" checked={realImages} onChange={event => setRealImages(event.target.checked)} /><span>{strings.s272}</span></label>
    <label>{strings.s273}<textarea value={suitability} onChange={event => setSuitability(event.target.value)} minLength={20} maxLength={3000} required={realImages} placeholder={strings.s274} /></label>
    <p className="small-note">{strings.s275}</p>
    {error && <Notice kind="warning">{error}</Notice>}
    <button className="button primary" disabled={busy}>{busy ? strings.s276 : strings.s277}</button>
  </form>;
};
