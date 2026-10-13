"""Owner-scoped runtime diagnostics. Never expose credentials or lease tokens."""
import os
from datetime import timezone
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec

from sqlalchemy import select, text

from backend.database import Experiment, Job, JobLease
from backend.evaluation import METRICS
from backend.leases import stamp
from backend.schema import HEAD


def status(db, project_id, store):
    dependencies = []
    db.execute(text('SELECT 1'))
    dependencies.append({'name': 'Database', 'status': 'ready', 'detail': f'{db.bind.dialect.name} · schema {HEAD}'})
    try:
        if store.kind == 's3':
            store.client.head_bucket(Bucket=store.bucket)
        elif store.kind == 'database':
            store.check_ready()
        else:
            import tempfile
            with tempfile.TemporaryFile(dir=store.root) as probe:
                probe.write(b'ready')
        dependencies.append({'name': 'Private artifact storage', 'status': 'ready', 'detail': store.kind})
    except Exception:
        dependencies.append({'name': 'Private artifact storage', 'status': 'unavailable', 'detail': 'Check the configured store and its server-side credentials.'})
    backend = os.getenv('WORKER_BACKEND', 'local')
    if backend == 'celery':
        try:
            from redis import Redis
            Redis.from_url(os.environ['REDIS_URL'], socket_connect_timeout=2, socket_timeout=2).ping()
            dependencies.append({'name': 'Redis broker', 'status': 'ready', 'detail': 'Connection verified; worker progress is shown separately.'})
        except Exception:
            dependencies.append({'name': 'Redis broker', 'status': 'unavailable', 'detail': 'Jobs remain in the durable database outbox until delivery resumes.'})
    packages = {}
    for package in ['torch', 'transformers', 'bert-score', 'diffusers', 'torch-fidelity', 'celery']:
        try:
            packages[package] = version(package)
        except PackageNotFoundError:
            packages[package] = None
    device = os.getenv('ML_DEVICE', 'auto')
    cuda = False
    if find_spec('torch'):
        import torch
        cuda = torch.cuda.is_available()
        if device == 'auto':
            device = 'cuda' if cuda else 'cpu'
    jobs = []
    current = stamp()
    query = select(Job, Experiment, JobLease).join(Experiment, Job.experiment_id == Experiment.id).outerjoin(JobLease, JobLease.job_id == Job.id).where(Experiment.project_id == project_id).order_by(Job.created_at.desc()).limit(50)
    for job, experiment, lease in db.execute(query):
        manifest = experiment.manifest
        heavy = manifest.get('output_source') == 'generate' or any(key in manifest['metrics'] for key in ['bertscore', 'clipscore', 'fid', 'inception'])
        active = bool(lease and lease.owner_token and lease.expires_at and lease.expires_at.replace(tzinfo=timezone.utc) > current)
        jobs.append({'id': job.id, 'experiment_id': experiment.id, 'name': experiment.name, 'status': job.status, 'stage': job.stage, 'progress': job.progress, 'attempts': job.attempts, 'queue': 'heavy' if heavy else 'cpu', 'lease_active': active, 'cancellation_requested': job.cancelled, 'error': job.error})
    return {'version': '0.3.0', 'worker_backend': backend, 'device': device, 'cuda_available': cuda, 'packages': packages, 'dependencies': dependencies, 'capabilities': METRICS, 'jobs': jobs, 'generation': {'text': bool(packages['torch'] and packages['transformers']), 'image': bool(packages['torch'] and packages['diffusers']), 'checkpoint_note': 'Registered generation models require an immutable revision. Checkpoints download on first use; access or download failures fail the job explicitly.'}}
