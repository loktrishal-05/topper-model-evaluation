'use client';


import { useI18n } from './localization';
import { strings } from '@/lib/ui-strings';

import { useEffect, useRef, useState } from 'react';
import { gsap } from 'gsap';
import dynamic from 'next/dynamic';
import { ArrowUpRight, Plus, X, Funnel, CalendarDots, Table, SquaresFour } from '@phosphor-icons/react';
import { copy } from '@/lib/i18n';
import { date } from '@/lib/api';
import { distribution, filterExperiments, measuredComparison } from '@/lib/dashboard';
import type { Shared } from './workbench';
import { Badge, Empty, PageHead } from './ui';

const DistributionChart = dynamic(() => import('./dashboard-charts').then(module => module.DistributionChart), { ssr: false, loading: () => <div className="chart-skeleton" aria-busy="true" /> });
const ModelChart = dynamic(() => import('./dashboard-charts').then(module => module.ModelChart), { ssr: false, loading: () => <div className="chart-skeleton" aria-busy="true" /> });

function MetricNumber({ value }: { value: number }) {
  const { strings, copy, t, locale } = useI18n();

  const node = useRef<HTMLSpanElement>(null);
  const previous = useRef(0);
  useEffect(() => {
    const target = node.current;
    if (!target || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const number = { value: previous.current };
    const tween = gsap.to(number, { value, duration: .55, ease: 'power3.out', onUpdate: () => { target.textContent = Math.round(number.value).toLocaleString(); } });
    previous.current = value;
    return () => { tween.kill(); target.textContent = value.toLocaleString(); };
  }, [value]);
  return <><span aria-hidden="true" ref={node}>{value.toLocaleString()}</span><span className="sr-only">{value.toLocaleString()}</span></>;
}

export function Dashboard({ workspace, navigate }: Shared) {
  const { strings, copy, t, locale } = useI18n();

  const [status, setStatus] = useState('all');
  const [verdict, setVerdict] = useState('all');
  const [dataset, setDataset] = useState('all');
  const [metric, setMetric] = useState('');
  const [slice, setSlice] = useState('all');
  const [selected, setSelected] = useState('');
  const [drawer, setDrawer] = useState('');
  const [board, setBoard] = useState(false);
  const c = copy.dashboard;
  const items = filterExperiments(workspace, status, verdict, dataset);
  const experiment = items.find(item => item.id === selected) || items[0];
  const metrics = Object.entries(experiment?.results.metrics || {}).filter(([, value]) => value.status === 'complete');
  const metricKey = metrics.some(([key]) => key === metric) ? metric : metrics[0]?.[0] || '';
  const actualSlice = experiment?.results.slices?.some(item => item.name === slice) ? slice : 'all';
  const comparisons = measuredComparison(experiment, metricKey, actualSlice);
  const statusData = distribution(workspace.experiments.filter(item => (dataset === 'all' || item.dataset_id === dataset) && (verdict === 'all' || item.decision.verdict === verdict)), 'status');
  const verdictData = distribution(workspace.experiments.filter(item => (dataset === 'all' || item.dataset_id === dataset) && (status === 'all' || item.status === status)), 'verdict');
  const detail = workspace.experiments.find(item => item.id === drawer);
  useEffect(() => { if (!drawer) return; document.getElementById('drawer-close')?.focus(); const handle = (event: KeyboardEvent) => { if (event.key === 'Escape') { setDrawer(''); document.getElementById(`inspect-${drawer}`)?.focus(); } }; window.addEventListener('keydown', handle); return () => window.removeEventListener('keydown', handle); }, [drawer]);
  const reset = () => { setStatus('all'); setVerdict('all'); setDataset('all'); setSlice('all'); };
  return <div className="dashboard-view"><PageHead title={c.title} description={c.body} action={<button className="button primary" onClick={() => navigate('new')}><Plus size={19} />{c.new}</button>} />
    <div className="dashboard-filterbar"><Funnel size={19} /><label>{c.status}<select value={status} onChange={event => setStatus(event.target.value)}><option value="all">{c.all}</option>{Array.from(new Set(workspace.experiments.map(item => item.status))).map(value => <option key={value} value={value}>{t(value)}</option>)}</select></label><label>{c.verdict}<select value={verdict} onChange={event => setVerdict(event.target.value)}><option value="all">{c.all}</option>{Array.from(new Set(workspace.experiments.map(item => item.decision.verdict))).map(value => <option key={value} value={value}>{t(value)}</option>)}</select></label><label>{c.dataset}<select value={dataset} onChange={event => setDataset(event.target.value)}><option value="all">{c.all}</option>{workspace.datasets.map(value => <option key={value.id} value={value.id}>{value.name}</option>)}</select></label>{(status !== 'all' || verdict !== 'all' || dataset !== 'all') && <button className="text-button" onClick={reset}>{c.reset}<X size={15} /></button>}</div>
    <div className="dashboard-kpis" aria-live="polite">{[
      { label: c.experiments, value: items.length, icon: 'experiments', note: c.metricNote },
      { label: c.cases, value: items.reduce((sum, item) => sum + item.case_count, 0), icon: 'datasets', note: c.caseNote },
      { label: c.measured, value: items.reduce((sum, item) => sum + Object.values(item.results.metrics || {}).filter(value => value.status === 'complete').length, 0), icon: 'overview', note: c.metricNote },
      { label: c.reports, value: workspace.reports.filter(report => items.some(item => item.id === report.experiment_id)).length, icon: 'reports', note: c.metricNote },
    ].map(item => <section key={item.label} className="dashboard-kpi"><div><span>{item.label}</span><strong className="number-tick"><MetricNumber value={item.value} /></strong><small>{item.note}</small></div><img src={`/brand/${item.icon}.webp`} alt="" width={64} height={64} /></section>)}</div>
    {!workspace.experiments.length ? <Empty title={c.noExperiments} action={<button className="button primary" onClick={() => navigate('datasets')}>{c.import}</button>}>{c.emptyBody}</Empty> : <>
      <div className="dashboard-charts-grid"><section className="chart-panel"><h2>{c.distribution}</h2><p>{c.distributionBody}</p><DistributionChart data={statusData} onSelect={value => setStatus(value === status ? 'all' : value)} /><div className="chart-filter-chips">{statusData.map(item => <button key={item.name} aria-pressed={status === item.name} onClick={() => setStatus(item.name === status ? 'all' : item.name)}>{t(item.name)}<b>{item.count}</b></button>)}</div></section>
        <section className="chart-panel verdict-panel"><h2>{c.breakdown}</h2><p>{c.breakdownBody}</p><DistributionChart data={verdictData} onSelect={value => setVerdict(value === verdict ? 'all' : value)} verdict /><div className="chart-filter-chips">{verdictData.map(item => <button key={item.name} aria-pressed={verdict === item.name} onClick={() => setVerdict(item.name === verdict ? 'all' : item.name)}>{t(item.name)}<b>{item.count}</b></button>)}</div></section></div>
      <section className="chart-panel quality-panel"><div className="quality-heading"><div><h2>{c.quality}</h2><p>{c.qualityBody}</p></div><label>{c.experiments}<select value={experiment?.id || ''} onChange={event => { setSelected(event.target.value); setSlice('all'); }}>{items.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label></div>
        <div className="quality-controls"><label>{c.metric}<select value={metricKey} onChange={event => setMetric(event.target.value)} disabled={!metrics.length}>{!metrics.length && <option>{c.unsupported}</option>}{metrics.map(([key, value]) => <option key={key} value={key}>{value.name}{value.scale ? ` (${value.scale})` : ''}</option>)}</select></label><label>{c.slice}<select value={actualSlice} onChange={event => setSlice(event.target.value)}><option value="all">{c.all}</option>{experiment?.results.slices?.map(value => <option key={value.name}>{value.name}</option>)}</select></label>{experiment && <button className="text-button" onClick={() => navigate('comparison', experiment.id)}>{c.inspect}<ArrowUpRight size={16} /></button>}</div>
        {comparisons.length ? <ModelChart data={comparisons} /> : <div className="chart-empty">{c.unavailable}</div>}
        {experiment?.results.slices?.length && metricKey ? <><p className="small-note">{experiment.results.metrics?.[metricKey]?.direction === 'lower' ? c.lower : c.higher}</p><div className="slice-heatmap" aria-label={c.slice}>{experiment.results.slices.map(item => {
          const value = item.metrics[metricKey]?.delta;
          const ready = experiment.results.metrics?.[metricKey]?.status === 'complete' && Number.isFinite(value);
          const improved = ready && value! > 0;
          return <button key={item.name} className={ready ? value === 0 ? 'unchanged' : improved ? 'improved' : 'regressed' : 'unavailable'} aria-pressed={actualSlice === item.name} onClick={() => setSlice(actualSlice === item.name ? 'all' : item.name)}><span>{item.name}</span><strong>{ready ? `${value! > 0 ? '+' : ''}${value!.toFixed(3)}` : '—'}</strong><small>{item.count} {c.cases}{ready && value === 0 ? ` · ${c.unchanged}` : ''}</small></button>;
        })}</div></> : null}
        <details className="chart-table-alt"><summary>{c.tableAlt}</summary><table><thead><tr><th>{c.metric}</th><th>{c.baseline}</th><th>{c.candidate}</th></tr></thead><tbody>{comparisons.map(value => <tr key={value.name}><td>{value.name}</td><td>{value.baseline}</td><td>{value.candidate}</td></tr>)}</tbody></table></details>
      </section>
      <section className="dashboard-experiments"><div className="section-head"><div><h2>{c.tableTitle}</h2><p>{c.tableBody}</p></div><div className="view-toggle"><button aria-pressed={!board} onClick={() => setBoard(false)}><Table size={17} />{c.table}</button><button aria-pressed={board} onClick={() => setBoard(true)}><SquaresFour size={17} />{c.board}</button></div></div>
        <p className="filtered-count" role="status">{c.selected}: {items.length}</p>
        {!items.length ? <Empty title={c.noExperiments} action={<button className="text-button" onClick={reset}>{c.reset}</button>}>{c.emptyBody}</Empty> : board ? <><p className="small-note">{c.boardNote}</p><div className="workflow-board">{Array.from(new Set(items.map(item => item.status))).map(state => <section key={state}><h3>{state}<span>{items.filter(item => item.status === state).length}</span></h3>{items.filter(item => item.status === state).map(item => <button key={item.id} className="workflow-card" onClick={() => navigate('comparison', item.id)}><strong>{item.name}</strong><small>{item.manifest.dataset.name}</small><Badge value={item.decision.verdict} /><ArrowUpRight size={16} /></button>)}</section>)}</div></> : <div className="panel table-scroll" tabIndex={0} role="region" aria-label={c.tableTitle}><table><thead><tr>{c.columns.map(label => <th key={label}>{label}</th>)}</tr></thead><tbody>{items.map(item => <tr key={item.id}><td><button id={`inspect-${item.id}`} className="table-link" onClick={() => setDrawer(item.id)}>{item.name}<ArrowUpRight size={16} /></button><small>{item.manifest.baseline.name} → {item.manifest.candidate.name}</small></td><td><Badge value={item.status} /></td><td><Badge value={item.decision.verdict} /></td><td>{item.case_count}</td><td>{date(item.created_at)}</td></tr>)}</tbody></table></div>}
      </section>
      <section className="chart-panel experiment-timeline"><div className="section-head"><div><h2>{c.timeline}</h2><p>{c.timelineBody}</p></div><CalendarDots size={24} /></div>{[...items].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 6).map(item => <button key={item.id} onClick={() => navigate('comparison', item.id)}><time dateTime={item.created_at}>{date(item.created_at)}</time><span>{item.name}</span><Badge value={item.status} /><ArrowUpRight size={16} /></button>)}</section>
    </>}
    {detail && <aside className="evidence-drawer" role="region" aria-labelledby="drawer-title"><button id="drawer-close" className="icon-button drawer-close" aria-label={c.close} onClick={() => { setDrawer(''); document.getElementById(`inspect-${drawer}`)?.focus(); }}><X size={22} /></button><img src="/brand/compare.webp" width={96} height={96} alt="" /><h2 id="drawer-title">{detail.name}</h2><p>{detail.manifest.dataset.name}</p><div className="drawer-badges"><Badge value={detail.status} /><Badge value={detail.decision.verdict} /></div><dl><dt>{c.baseline}</dt><dd>{detail.manifest.baseline.name}</dd><dt>{c.candidate}</dt><dd>{detail.manifest.candidate.name}</dd><dt>{c.cases}</dt><dd>{detail.case_count}</dd></dl><button className="button primary" onClick={() => navigate('comparison', detail.id)}>{c.inspect}<ArrowUpRight size={18} /></button></aside>}
  </div>;
}
