"""Local/Celery execution with durable dispatch, leases and fenced evidence writes."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock, Thread
import os
from datetime import timedelta

from sqlalchemy import or_, select, update as sql_update

from backend.database import Experiment, Job, JobLease, Session
from backend.evaluation import digest, evaluate, metric_contract
from backend.evidence_records import materialized_cases, sync_generations, sync_metrics
from backend.checkpoints import load_case as load_checkpoint, save_case as save_checkpoint
from backend.leases import LeaseLost, claim, duration, ensure, fence, heartbeat, release, stamp
import logging

logger = logging.getLogger(__name__)


def heavy(manifest):
    return manifest.get('output_source') == 'generate' or any(name in manifest['metrics'] for name in ['bertscore', 'clipscore', 'fid', 'inception'])


def queue_name(kind):
    return os.getenv('CELERY_QUEUE_PREFIX', 'topper') + '.' + kind

pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='topper-cpu')
active = set()
lock = Lock()


class Cancelled(Exception):
    pass


def enqueue(experiment_id):
    if os.getenv('WORKER_BACKEND', 'local') == 'celery':
        from backend.tasks import evaluate_task
        with Session() as db:
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            if not job or job.status not in ['queued', 'running']:
                return
            ensure(db, job.id)
            lease = db.get(JobLease, job.id)
            current = stamp()
            sent = lease.dispatched_at and lease.dispatched_at.replace(tzinfo=current.tzinfo)
            if sent and sent > current - timedelta(seconds=20):
                return
            db.commit()
            experiment = db.get(Experiment, experiment_id)
            queue = queue_name('gpu' if heavy(experiment.manifest) else 'cpu')
            try:
                evaluate_task.apply_async(args=[experiment_id], queue=queue)
            except Exception:
                logger.exception('Broker dispatch failed for experiment %s; durable job retained', experiment_id)
                # The queued database job is a durable outbox; dispatcher will retry.
                return
            lease.dispatched_at = current
            db.commit()
        return
    with lock:
        if experiment_id in active:
            return
        active.add(experiment_id)
    pool.submit(run, experiment_id)


def run(experiment_id):
    token = None
    job_id = None
    stop = Event()
    try:
        with Session() as db:
            experiment = db.get(Experiment, experiment_id)
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            if not job or job.status not in ['queued', 'running']:
                return
            job_id = job.id
        token = claim(job_id, os.getenv('GPU_RESOURCE_ID', 'heavy-worker') if heavy(experiment.manifest) else None)
        if token is None:
            return

        def renew():
            while not stop.wait(max(1, duration() // 3)):
                if not heartbeat(job_id, token):
                    return
        Thread(target=renew, daemon=True, name='topper-lease-heartbeat').start()
        with Session() as db:
            fence(db, job_id, token)
            experiment = db.get(Experiment, experiment_id)
            job = db.get(Job, job_id)
            if job.status not in ['queued', 'running']:
                return
            if job.cancelled:
                raise Cancelled()
            job.status = experiment.status = 'running'
            job.attempts += 1
            job.error = None
            job.logs = [*job.logs, f'Attempt {job.attempts}: frozen manifest loaded.']
            db.commit()
            manifest = experiment.manifest
        if manifest.get('checksum') != digest({key: value for key, value in manifest.items() if key != 'checksum'}):
            raise ValueError('Frozen manifest integrity check failed. Do not replay modified evidence.')
        for name, contract in manifest.get('metric_contract', {}).items():
            if contract != metric_contract([name])[name]:
                raise ValueError(f'{name} implementation or settings changed since freezing. Create a new evaluation revision with the current metric contract.')
        with Session() as db:
            fence(db, job_id, token)
            sync_generations(db, db.get(Experiment, experiment_id))
            db.commit()

        def update(stage, progress):
            with Session() as db:
                fence(db, job_id, token)
                job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
                if job.cancelled:
                    raise Cancelled()
                if job.stage != stage:
                    job.logs = [*job.logs[-49:], stage]
                job.stage = stage
                job.progress = progress
                db.commit()

        reused = 0

        def load_case(case):
            nonlocal reused
            with Session() as db:
                row = load_checkpoint(db, db.get(Experiment, experiment_id), case)
                if row is not None:
                    reused += 1
                return row

        def save_case(case, row):
            with Session() as db:
                fence(db, job_id, token)
                job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
                if job.cancelled:
                    raise Cancelled()
                save_checkpoint(db, db.get(Experiment, experiment_id), case, row)
                db.commit()

        if manifest.get('output_source') == 'generate':
            from backend.generation import generate_outputs, generation_contract
            if manifest.get('generation_contract') and manifest['generation_contract'] != generation_contract(manifest['dataset']['task'] == 'text-to-image'):
                raise ValueError('Generation runtime changed since freezing. Restore the pinned runtime or create a new experiment.')
            generate_outputs(experiment_id, job_id, token, update)
        with Session() as db:
            experiment = db.get(Experiment, experiment_id)
            cases = materialized_cases(db, experiment)
            if manifest['dataset'].get('task') == 'text-to-image':
                from backend.image_evaluation import evaluate_images, freeze_artifacts
                frozen = freeze_artifacts(db, cases, experiment.project_id)
                for artifact_id, expected in manifest.get('artifacts', {}).items():
                    if frozen.get(artifact_id) != expected:
                        raise ValueError('Frozen image provenance changed. Create a new revision.')
                results = evaluate_images(db, experiment, cases, frozen, update)
                results['artifacts'] = frozen
            else:
                results = evaluate(cases, manifest['metrics'], manifest['seed'], update, load_case=load_case, save_case=save_case)
        if manifest.get('output_source') == 'generate':
            results['output_cases'] = cases
            results['outputs_checksum'] = digest(cases)
        with Session() as db:
            fence(db, job_id, token)
            experiment = db.get(Experiment, experiment_id)
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            if job.cancelled:
                raise Cancelled()
            experiment.results = results
            sync_metrics(db, experiment)
            experiment.status = job.status = 'complete'
            job.progress = 100
            job.stage = 'Evidence ready'
            job.logs = [*job.logs, f'{reused} case checkpoints reused; corpus metrics and uncertainty recomputed.', 'Results persisted. Release decision is separate from execution status.']
            db.commit()
    except LeaseLost:
        pass
    except Exception as exc:
        with Session() as db:
            if token is None:
                raise
            try:
                fence(db, job_id, token)
            except LeaseLost:
                return
            experiment = db.get(Experiment, experiment_id)
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            if job and experiment:
                experiment.status = job.status = 'cancelled' if isinstance(exc, Cancelled) else 'failed'
                job.error = None if isinstance(exc, Cancelled) else str(exc)[:1500]
                job.logs = [*job.logs, 'Cancelled.' if isinstance(exc, Cancelled) else 'Evaluation failed; inspect error and retry.']
                db.commit()
    finally:
        stop.set()
        if token and job_id:
            release(job_id, token)
        with lock:
            active.discard(experiment_id)
        # Retry/recovery can be requested between terminal persistence and lock release.
        # Do not strand that new queued request behind the departing invocation.
        with Session() as db:
            pending = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            should_requeue = token is not None and pending is not None and pending.status == 'queued' and not pending.cancelled
        if should_requeue:
            enqueue(experiment_id)


def recover():
    with Session() as db:
        pending = db.scalars(select(Job).where(Job.status.in_(['running', 'queued']))).all()
        ids = []
        current = stamp()
        for job in pending:
            ensure(db, job.id)
            lease = db.get(JobLease, job.id)
            idle = db.execute(sql_update(JobLease).execution_options(synchronize_session=False).where(JobLease.job_id == job.id, or_(JobLease.owner_token.is_(None), JobLease.expires_at <= current)).values(dispatched_at=JobLease.dispatched_at))
            if idle.rowcount != 1:
                continue
            db.refresh(job)
            if job.status not in ['queued', 'running']:
                continue
            if job.cancelled:
                job.status = 'cancelled'
                db.get(Experiment, job.experiment_id).status = 'cancelled'
                job.logs = [*job.logs[-49:], 'Cancellation completed during recovery; partial evidence retained.']
                continue
            if job.status == 'running':
                job.logs = [*job.logs[-49:], 'Expired worker lease recovered; verified checkpoints will be reused.']
            job.status = 'queued'
            db.get(Experiment, job.experiment_id).status = 'queued'
            ids.append(job.experiment_id)
        db.commit()
    for experiment_id in ids:
        enqueue(experiment_id)


def start_dispatcher():
    stop = Event()
    def dispatch():
        while not stop.wait(5):
            try:
                recover()
            except Exception:
                logger.exception('Durable dispatch recovery failed; retrying next tick')
                # Durable state remains queued; retry next tick instead of dropping jobs.
                continue
    Thread(target=dispatch, daemon=True, name='topper-outbox-dispatcher').start()
    return stop
