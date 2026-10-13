import os
import subprocess
import sys
import time
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.database import Dataset, Experiment, Job, MetricRecord, Session
from backend.evaluation import dataset_health, digest, metric_contract
from backend.main import app
from backend.tests.test_api import login, wait_complete
from backend.worker import recover


def test_actual_worker_process_kill_preserves_case_checkpoints():
    with TestClient(app) as client:
        login(client)
        source_id = client.get('/api/workspace').json()['experiments'][0]['id']
        cases = [{'id': f'kill-{i}', 'input': f'Source {i}', 'reference': f'The red fox jumps over the fence number {i}.', 'baseline': f'The red fox jumps over the fence number {i}.', 'candidate': f'The red fox jumps over the fence number {i}.', 'tags': []} for i in range(40)]
        with Session() as db:
            source = db.get(Experiment, source_id)
            dataset = Dataset(id=uuid4().hex, name='Worker-kill fixture', task='summarization', cases=cases, checksum=digest(cases), health=dataset_health(cases), synthetic=True)
            db.add(dataset)
            db.flush()
            manifest = {**source.manifest, 'cases': cases, 'metrics': ['bleu', 'rougeL'], 'metric_contract': metric_contract(['bleu', 'rougeL'])}
            manifest['checksum'] = digest({k: v for k, v in manifest.items() if k != 'checksum'})
            experiment = Experiment(id=uuid4().hex, name='Killed worker fixture', dataset_id=dataset.id, manifest=manifest)
            db.add(experiment)
            db.flush()
            db.add(Job(id=uuid4().hex, experiment_id=experiment.id))
            db.commit()
            experiment_id = experiment.id
        process = subprocess.Popen([sys.executable, '-c', f'from backend.worker import run; run("{experiment_id}")'], env=os.environ.copy())
        try:
            count = 0
            for _ in range(500):
                with Session() as db:
                    count = db.scalar(select(func.count()).select_from(MetricRecord).where(MetricRecord.experiment_id == experiment_id, MetricRecord.scope_case != ''))
                if count >= 2:
                    break
                if process.poll() is not None:
                    break
                time.sleep(.02)
            assert count >= 2, 'Worker failed to checkpoint real case scores before interruption.'
            assert process.poll() is None, 'Fixture worker finished before a real process-kill could be tested.'
            process.kill()
            process.wait(timeout=10)
            time.sleep(3.2)  # Recovery respects fencing until the dead worker's short test lease expires.
            with Session() as db:
                saved = db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == experiment_id, MetricRecord.scope_case != '')).all()
                original_scores = {record.id: record.score for record in saved}
                assert db.get(Experiment, experiment_id).results == {}
            recover()
            # Recovery recomputes corpus bootstrap for 40 cases; allow a slower CI host.
            result = wait_complete(client, experiment_id, timeout=60)
            assert any('checkpoints reused' in log and not log.startswith('0 ') for log in result['job']['logs'])
            with Session() as db:
                rows = db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == experiment_id, MetricRecord.scope_case != '')).all()
                assert len(rows) == 80
                assert all(record.score == original_scores[record.id] for record in rows if record.id in original_scores)
            assert result['results']['metrics']['rougeL']['delta'] == 0
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
