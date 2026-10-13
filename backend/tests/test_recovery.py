import sqlite3
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.database import Experiment, Job, Session
from backend.main import app
from backend.worker import enqueue, recover
from backend.tests.test_api import login, wait_complete
from scripts.backup import backup_database
from backend.evaluation import digest


def test_persisted_cancellation_retry_and_restart_recovery():
    with TestClient(app) as client:
        login(client)
        initial = client.get('/api/workspace').json()['experiments'][0]
        with Session() as db:
            source = db.get(Experiment, initial['id'])
            experiment = Experiment(id=str(uuid4()), name='Cancellation fixture', dataset_id=source.dataset_id, manifest=source.manifest)
            db.add(experiment)
            db.flush()
            job = Job(id=str(uuid4()), experiment_id=experiment.id, cancelled=True)
            db.add(job)
            db.commit()
            experiment_id = experiment.id
        enqueue(experiment_id)
        import time
        for _ in range(100):
            status = client.get(f'/api/experiments/{experiment_id}').json()['status']
            if status == 'cancelled':
                break
            time.sleep(.02)
        assert status == 'cancelled'
        assert client.post(f'/api/experiments/{experiment_id}/retry', json={}).status_code == 200
        first = wait_complete(client, experiment_id)
        with Session() as db:
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            job.status = 'running'
            db.get(Experiment, experiment_id).status = 'running'
            db.commit()
        recover()
        after = wait_complete(client, experiment_id)
        assert after['results'] == first['results']
        assert after['job']['attempts'] >= 2
        assert any('Expired worker lease recovered' in item for item in after['job']['logs'])


def test_consistent_backup_and_restore_read(tmp_path):
    source = tmp_path / 'source.db'
    with sqlite3.connect(source) as db:
        db.execute('CREATE TABLE evidence (checksum TEXT)')
        db.execute('INSERT INTO evidence VALUES (?)', ('frozen-fixture',))
    destination = backup_database(source, tmp_path / 'snapshot.db')
    with sqlite3.connect(destination) as restored:
        assert restored.execute('SELECT checksum FROM evidence').fetchone()[0] == 'frozen-fixture'
        assert restored.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'


def test_worker_rejects_changed_frozen_metric_contract():
    from copy import deepcopy
    import time
    with TestClient(app) as client:
        login(client)
        initial = client.get('/api/workspace').json()['experiments'][0]
        with Session() as db:
            source = db.get(Experiment, initial['id'])
            manifest = deepcopy(source.manifest)
            metric = next(iter(manifest['metric_contract']))
            manifest['metric_contract'][metric]['version'] = 'changed-fixture-version'
            manifest['checksum'] = digest({key: value for key, value in manifest.items() if key != 'checksum'})
            experiment = Experiment(id=str(uuid4()), name='Metric drift fixture', dataset_id=source.dataset_id, manifest=manifest)
            db.add(experiment)
            db.flush()
            db.add(Job(id=str(uuid4()), experiment_id=experiment.id))
            db.commit()
            experiment_id = experiment.id
        enqueue(experiment_id)
        for _ in range(100):
            result = client.get(f'/api/experiments/{experiment_id}').json()
            if result['status'] == 'failed':
                break
            time.sleep(.02)
        assert result['status'] == 'failed'
        assert 'implementation or settings changed' in result['job']['error']
        assert result['results'] == {}
