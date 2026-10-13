"""Real Celery/Redis process lifecycle checks in an isolated database and queue."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
directory = root / 'data/verification' / f'execution-{uuid4().hex[:10]}'
directory.mkdir(parents=True)
os.environ.update(DATABASE_URL=f'sqlite:///{(directory / "test.db").as_posix()}', DEMO_MODE='true', WORKER_BACKEND='celery', ENABLE_ML_METRICS='false', ENABLE_DISPATCHER='true', JOB_LEASE_SECONDS='6', CELERY_QUEUE_PREFIX='topper-test-' + uuid4().hex, ARTIFACT_ROOT=str(directory / 'artifacts'), ARTIFACT_SIGNING_KEY='synthetic-only-execution-test-signing-key')
os.environ.setdefault('REDIS_URL', 'redis://127.0.0.1:16380/0')
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.database import Experiment, Job, JobLease, MetricRecord, Session
from backend.main import app
from backend.tasks import evaluate_task
from backend.worker import queue_name, recover


def wait(predicate, seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(.1)
    raise AssertionError('Timed out waiting for real process/service evidence.')


def job_state(eid):
    with Session() as db:
        job = db.scalar(select(Job).where(Job.experiment_id == eid))
        lease = db.get(JobLease, job.id)
        return {'status': job.status, 'attempts': job.attempts, 'owner': lease.owner_token if lease else None, 'logs': job.logs, 'error': job.error}


def start_worker():
    log = (directory / f'worker-{uuid4().hex[:6]}.log').open('w', encoding='utf-8')
    process = subprocess.Popen([sys.executable, '-m', 'celery', '-A', 'backend.celery_app:celery', 'worker', '--pool=solo', '--concurrency=1', '-Q', queue_name('cpu'), '--loglevel=INFO', '--hostname=topper-test@%h'], cwd=root, env=os.environ.copy(), stdout=log, stderr=subprocess.STDOUT)
    return process, log


def create(client, models, count):
    cases = [{'id': f'case-{i}', 'input': f'Synthetic source {i}', 'reference': f'The red fox jumps over the fence number {i}.', 'baseline': f'The red fox jumps over the fence number {i}.', 'candidate': f'The red fox jumps over the fence number {i}.', 'tags': []} for i in range(count)]
    dataset = client.post('/api/datasets', json={'name': 'Synthetic process lifecycle fixture', 'synthetic': True, 'cases': cases}).json()
    response = client.post('/api/experiments', json={'name': 'Synthetic lifecycle comparison', 'dataset_id': dataset['id'], 'baseline_id': models[0]['id'], 'candidate_id': models[1]['id'], 'metrics': ['bleu', 'rougeL']})
    assert response.status_code == 200, response.text
    return response.json()['id']


if __name__ == '__main__':
    process = log = None
    evidence = {}
    broker = os.getenv('TEST_REDIS_CONTAINER', 'topper-redis-pilot-20261013')
    assert broker.startswith('topper-redis-pilot-'), 'Only the explicitly isolated test broker may be stopped.'
    try:
        with TestClient(app) as client:
            assert client.post('/api/auth/login', json={'email': 'demo@topper.local', 'password': 'topper-demo-2026'}).status_code == 200
            models = client.get('/api/workspace').json()['models']
            process, log = start_worker()
            eid = create(client, models, 400)
            wait(lambda: job_state(eid)['status'] == 'running')
            live = job_state(eid)
            with TestClient(app):
                after_restart = job_state(eid)
                assert after_restart['owner'] == live['owner'] and after_restart['attempts'] == live['attempts']
            evidence['api_restart_preserves_healthy_lease'] = True
            for _ in range(3):
                evaluate_task.apply_async(args=[eid], queue=queue_name('cpu'))
            def checkpointed():
                with Session() as db:
                    return db.scalar(select(MetricRecord.id).where(MetricRecord.experiment_id == eid, MetricRecord.scope_case != ''))
            wait(checkpointed)
            assert process.poll() is None
            process.kill(); process.wait(timeout=15); log.close()
            with Session() as db:
                original = {r.id: r.score for r in db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == eid))}
            process, log = start_worker()
            wait(lambda: job_state(eid)['status'] == 'complete', 240)
            assert job_state(eid)['attempts'] == 2, job_state(eid)
            with Session() as db:
                rows = db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == eid)).all()
                assert len(rows) == 804
                assert all(r.score == original[r.id] for r in rows if r.id in original)
            evidence['termination_duplicate_delivery_recovery'] = {'attempts': 2, 'preserved_records': len(original), 'final_records': len(rows)}
            cancel_id = create(client, models, 400)
            wait(lambda: job_state(cancel_id)['status'] == 'running')
            assert client.post(f'/api/experiments/{cancel_id}/cancel', json={}).status_code == 200
            wait(lambda: job_state(cancel_id)['status'] == 'cancelled')
            assert client.post(f'/api/experiments/{cancel_id}/retry', json={}).status_code == 200
            wait(lambda: job_state(cancel_id)['status'] == 'complete', 240)
            evidence['cancel_retry_preserves_evidence'] = True
            subprocess.run(['docker', 'stop', broker], check=True, capture_output=True)
            down_id = create(client, models, 2)
            assert job_state(down_id)['status'] == 'queued'
            subprocess.run(['docker', 'start', broker], check=True, capture_output=True)
            wait(lambda: job_state(down_id)['status'] == 'complete', 120)
            evidence['broker_outage_durable_dispatch'] = True
        (directory / 'verification.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
        print('Real distributed execution checks passed:', directory / 'verification.json')
    finally:
        subprocess.run(['docker', 'start', broker], capture_output=True)
        if process and process.poll() is None:
            process.terminate(); process.wait(timeout=15)
        if log:
            log.close()
