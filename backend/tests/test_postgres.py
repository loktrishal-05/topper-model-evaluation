"""Optional real PostgreSQL integration, isolated in a unique test-owned schema."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from backend.database import Dataset, DatasetCase, Experiment, Generation, MetricRecord, Model
from backend.evaluation import dataset_health, digest, evaluate, metric_contract
from backend.evidence_records import sync_dataset, sync_generations, sync_metrics
from backend.schema import require_current_schema, upgrade_database


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL'), reason='Set TEST_POSTGRES_URL for an isolated real PostgreSQL integration test.')
def test_real_postgres_migration_normalization_and_metric_roundtrip():
    url = os.environ['TEST_POSTGRES_URL']
    schema = f'topper_test_{uuid4().hex}'
    admin = create_engine(url)
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(url, connect_args={'options': f'-csearch_path={schema}'})
    try:
        upgrade_database(engine)
        require_current_schema(engine)
        cases = [
            {'id': 'a', 'input': 'The fox jumps.', 'reference': 'The red fox jumps over the fence.', 'baseline': 'A fox jumps.', 'candidate': 'The red fox jumps over the fence.', 'tags': ['safety']},
            {'id': 'b', 'input': 'The bird flies.', 'reference': 'The blue bird flies above the lake.', 'baseline': 'A bird flies.', 'candidate': 'The blue bird flies above the lake.', 'tags': ['science']},
        ]
        with Session(engine) as db:
            dataset = Dataset(id=uuid4().hex, name='PostgreSQL fixture', task='summarization', cases=cases, checksum=digest(cases), health=dataset_health(cases), synthetic=True)
            models = [Model(id=uuid4().hex, name=f'Fixture {side}', provider='Imported fixture', revision='pinned-v1', config={}) for side in ['baseline', 'candidate']]
            db.add_all([dataset, *models])
            db.flush()
            sync_dataset(db, dataset)
            manifest = {'cases': cases, 'seed': 42, 'metrics': ['bleu', 'rougeL'], 'metric_contract': metric_contract(['bleu', 'rougeL']), 'baseline': {'id': models[0].id, 'revision': 'pinned-v1'}, 'candidate': {'id': models[1].id, 'revision': 'pinned-v1'}}
            manifest['checksum'] = digest(manifest)
            experiment = Experiment(id=uuid4().hex, name='PostgreSQL fixture run', dataset_id=dataset.id, manifest=manifest, status='complete', results=evaluate(cases, ['bleu', 'rougeL'], 42, lambda *args: None))
            db.add(experiment)
            db.flush()
            sync_generations(db, experiment)
            sync_metrics(db, experiment)
            db.commit()
            # Replay cannot duplicate normalized evidence.
            sync_generations(db, experiment)
            sync_metrics(db, experiment)
            db.commit()
            assert len(db.scalars(select(DatasetCase)).all()) == 2
            assert len(db.scalars(select(Generation)).all()) == 4
            records = db.scalars(select(MetricRecord)).all()
            assert len(records) == 8  # two aggregate metrics × two models + two cases × ROUGE × two models
            candidate_bleu = next(record for record in records if record.metric == 'bleu' and record.side == 'candidate')
            assert candidate_bleu.score == pytest.approx(100)
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
