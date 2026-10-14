'use client';
import { useI18n } from './localization';

import { strings } from '@/lib/ui-strings';
import { useCallback, useEffect, useState } from 'react';
import { ArrowUpRight, ArrowClockwise } from '@phosphor-icons/react';
import { api } from '@/lib/api';
import type { Metric } from '@/lib/types';
import type { Shared } from './workbench';
import { Badge, Empty, Loading, Notice, PageHead, SectionHead } from './ui';

type Runtime = {
  version: string; worker_backend: string; device: string; cuda_available: boolean;
  packages: Record<string, string | null>;
  dependencies: { name: string; status: string; detail: string }[];
  capabilities: Record<string, Metric>;
  generation: { text: boolean; image: boolean; checkpoint_note: string };
  jobs: { id: string; experiment_id: string; name: string; status: string; stage: string; progress: number; attempts: number; queue: string; lease_active: boolean; cancellation_requested: boolean; error: string | null }[];
};

export const Operations = ({ navigate }: Shared) => {
  const { strings, copy, t, locale } = useI18n();

  const [runtime, setRuntime] = useState<Runtime | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true);
    try { setRuntime(await api<Runtime>('/system')); setError(''); }
    catch (exc) { setError((exc as Error).message); }
    finally { setBusy(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  return <>
    <PageHead title={strings.s293} description={t("Check the services behind your evidence and follow work across execution queues.")} action={<button className="button" disabled={busy} onClick={load}><ArrowClockwise size={18} />{busy ? t('Checking…') : t('Refresh status')}</button>} />
    {error && <Notice kind="warning">{error}</Notice>}
    {!runtime ? !error && <Loading text={t("Checking runtime dependencies…")} /> : <>
      <div className="panel"><SectionHead title={strings.s294} action={<span className="table-caption">{t("TOPPER")}{runtime.version}</span>}>{strings.s295}</SectionHead>
        <div className="gate-checks">{runtime.dependencies.map(item => <div key={item.name}><div><strong>{item.name}</strong><p>{item.detail}</p></div><Badge value={item.status} /></div>)}</div>
        <p className="small-note">{strings.s296}{runtime.worker_backend === 'celery' ? strings.s297 : strings.s298} {strings.s299}{runtime.device} {strings.s300}{runtime.cuda_available ? t('available') : t('unavailable')}</p>
      </div>
      <div className="panel"><SectionHead title={strings.s301}>{strings.s302}</SectionHead>
        {runtime.jobs.length ? <div className="table-scroll" tabIndex={0} role="region" aria-label={strings.s303}><table><thead><tr><th>{strings.s304}</th><th>{strings.s305}</th><th>{strings.s306}</th><th>{strings.s307}</th><th>{strings.s308}</th></tr></thead><tbody>{runtime.jobs.map(job => <tr key={job.id}>
          <td><button className="table-link" onClick={() => navigate('overview', job.experiment_id)}>{job.name}<ArrowUpRight size={16} /></button><small>{job.error || job.stage}</small></td>
          <td><Badge value={job.status} />{job.cancellation_requested && job.status === 'running' && <small>{strings.s041}</small>}</td>
          <td>{job.queue}<small>{job.lease_active ? strings.s309 : strings.s310}</small></td><td>{job.progress}%</td><td>{job.attempts}</td>
        </tr>)}</tbody></table></div> : <Empty title={strings.s311}>{strings.s312}</Empty>}
      </div>
      <div className="panel"><SectionHead title={strings.s313}>{strings.s314}</SectionHead>
        <p>{strings.s315}{runtime.generation.text ? strings.s316 : strings.s317} {strings.s318}{runtime.generation.image ? strings.s316 : strings.s317}</p>
        <p className="small-note">{runtime.generation.checkpoint_note}</p>
        <div className="table-scroll" tabIndex={0} role="region" aria-label={strings.s319}><table><thead><tr><th>{strings.s063}</th><th>{strings.s320}</th><th>{strings.s321}</th><th>{strings.s322}</th></tr></thead><tbody>{Object.entries(runtime.capabilities).map(([key, metric]) => <tr key={key}><td>{metric.name}</td><td><Badge value={metric.available ? 'Configured' : 'Unavailable'} /></td><td>{metric.level}</td><td>{metric.version || metric.reason}</td></tr>)}</tbody></table></div>
        <details><summary>{strings.s323}</summary><pre>{JSON.stringify(runtime.packages, null, 2)}</pre></details>
      </div>
      <Notice>{strings.s324}<code>{strings.s325}</code> {strings.s326}<code>{strings.s327}</code>{strings.s328}</Notice>
    </>}
  </>;
};
