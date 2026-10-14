'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useEffect, useState } from 'react';
import { api, score } from '@/lib/api';
import type { Experiment } from '@/lib/types';
import { Badge, Empty, Loading, Notice, SectionHead } from './ui';

type RecordRow = { id: string; metric?: string; side: string; scope_case?: string; case_id?: string; status?: string; score?: number | null; output?: string; seed?: number; detail?: Record<string, unknown>; provenance?: Record<string, unknown>; checksum?: string };
type Page = { records: RecordRow[]; page: number; page_size: number; total: number };

export const EvidenceRecords = ({ experiment }: { experiment: Experiment }) => {
  const { strings, copy, t, locale } = useI18n();

  const [kind, setKind] = useState('evidence-records');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Page | null>(null);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let alive = true;
    setData(null); setError('');
    api<Page>(`/experiments/${experiment.id}/${kind}?page=${page}&page_size=25`).then(value => { if (alive) setData(value); }).catch(exc => { if (alive) setError(exc.message); });
    return () => { alive = false; };
  }, [experiment.id, kind, page, revision]);
  const collectionMetrics = Object.values(experiment.results.metrics || {}).filter(metric => metric.level === 'collection');
  return <>
    {collectionMetrics.length > 0 && <div className="panel"><SectionHead title={strings.s164}>{strings.s165}</SectionHead>
      {collectionMetrics.map(metric => <details key={metric.name}><summary>{metric.name} · {metric.status} · {metric.count || 0} {strings.s166}</summary><p>{metric.limitation || metric.reason}</p><p>{strings.s167}{metric.reference_count || 0} {strings.s168}{metric.decision_grade ? t('yes') : t('no')}</p><pre>{JSON.stringify(metric.configuration || {}, null, 2)}</pre></details>)}
      {Object.entries(experiment.results.collections || {}).map(([side, collection]) => <details key={side}><summary>{side} · {collection.ids.length} {strings.s169}{collection.unique} {strings.s170}</summary><pre>{JSON.stringify(collection, null, 2)}</pre></details>)}
      <details><summary>{strings.s171}</summary><pre>{JSON.stringify(experiment.results.uncertainty, null, 2)}</pre></details>
    </div>}
    <SectionHead title={strings.s172}>{strings.s173}</SectionHead>
    <div className="filter-bar"><label>{strings.s174}<select value={kind} onChange={event => { setKind(event.target.value); setPage(1); }}><option value="evidence-records">{strings.s175}</option><option value="generations">{strings.s176}</option></select></label><button className="button" onClick={() => setRevision(value => value + 1)}>{strings.s177}</button></div>
    {error && <Notice kind="warning">{error}</Notice>}
    {!data ? !error && <Loading text={t("Loading persisted evidence…")} /> : !data.records.length ? <Empty title={strings.s178}>{strings.s179}</Empty> : <>
      <div className="panel table-scroll" tabIndex={0} role="region" aria-label={strings.s180}><table><thead><tr><th>{strings.s181}</th><th>{strings.s182}</th><th>{kind === 'generations' ? strings.s183 : t('Measurement')}</th><th>{strings.s184}</th></tr></thead><tbody>{data.records.map(record => <tr key={record.id}>
        <td><code>{record.case_id || record.scope_case || strings.s185}</code></td><td>{record.side}</td>
        <td>{kind === 'generations' ? <><span>{strings.s186}{record.seed}</span><small>{String(record.provenance?.source || strings.s187)}</small></> : <><strong>{record.metric} · {score(record.score ?? undefined, 4)}</strong><small><Badge value={record.status || 'unknown'} /></small></>}</td>
        <td><details><summary>{kind === 'generations' ? strings.s188 : strings.s189}</summary><pre>{JSON.stringify(kind === 'generations' ? { output: record.output, checksum: record.checksum, provenance: record.provenance } : record.detail, null, 2)}</pre></details></td>
      </tr>)}</tbody></table></div>
      <div className="form-actions"><button className="button" disabled={page === 1} onClick={() => setPage(value => value - 1)}>{strings.s190}</button><span>{strings.s191}{page} {strings.s091}{Math.max(1, Math.ceil(data.total / data.page_size))} · {data.total} {strings.s192}</span><button className="button" disabled={page * data.page_size >= data.total} onClick={() => setPage(value => value + 1)}>{strings.s193}</button></div>
    </>}
  </>;
};
