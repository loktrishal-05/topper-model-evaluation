import json
from alembic import command
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect, select, text

from backend.migrations.legacy_schema import metadata as legacy
from backend.migrations.normalized_schema import metadata as normalized
from backend.schema import HEAD, configuration, upgrade_database
from backend.demo import EXAMPLES
from backend.evaluation import digest


def test_fresh_migration_and_no_schema_drift(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "fresh.db"}')
    upgrade_database(engine)
    with engine.connect() as connection:
        assert MigrationContext.configure(connection).get_current_revision() == HEAD
        tables = set(inspect(connection).get_table_names())
        assert set(normalized.tables).issubset(tables)
        from alembic.autogenerate import compare_metadata
        from backend.database import Base
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_legacy_adoption_backfills_without_changing_snapshots(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "legacy.db"}')
    legacy.create_all(engine)
    rows = [{'id': 'case-1', 'input': 'Source', 'reference': 'Reference text', 'baseline': 'Baseline', 'candidate': 'Candidate', 'tags': ['safety']}]
    manifest = {'cases': rows, 'seed': 42, 'baseline': {'id': 'base', 'revision': 'v1'}, 'candidate': {'id': 'candidate', 'revision': 'v2'}}
    manifest['checksum'] = digest(manifest)
    snapshot = {'immutable': 'original', 'number': 1.0}
    with engine.begin() as connection:
        connection.execute(legacy.tables['models'].insert(), [{'id': key, 'project_id': 'default', 'name': key, 'provider': 'fixture', 'revision': 'v1', 'config': {}, 'created_at': __import__('datetime').datetime.now()} for key in ['base', 'candidate']])
        connection.execute(legacy.tables['datasets'].insert().values(id='dataset', project_id='default', name='Legacy', task='summarization', version=1, checksum=digest(rows), cases=rows, health={}, synthetic=True, created_at=__import__('datetime').datetime.now()))
        connection.execute(legacy.tables['experiments'].insert().values(id='exp', project_id='default', name='Legacy exp', dataset_id='dataset', manifest=manifest, status='complete', results={}, created_at=__import__('datetime').datetime.now()))
        connection.execute(legacy.tables['reports'].insert().values(id='report', project_id='default', experiment_id='exp', snapshot=snapshot, checksum=digest(snapshot), created_at=__import__('datetime').datetime.now()))
        connection.execute(legacy.tables['users'].insert().values(id='reviewer', email='legacy@example.test', name='Historical reviewer', password='unused', role='reviewer', project_id='default'))
        connection.execute(legacy.tables['ratings'].insert().values(id='rating', experiment_id='exp', case_id='case-1', reviewer_id='reviewer', presentation=['baseline', 'candidate'], choice='tie', scores={'A_faithfulness': 3, 'A_clarity': 3, 'B_faithfulness': 3, 'B_clarity': 3}, note='Historical fixture', submitted=True, created_at=__import__('datetime').datetime.now()))
    upgrade_database(engine, allow_legacy_adoption=True)
    upgrade_database(engine, allow_legacy_adoption=True)
    with engine.connect() as connection:
        assert connection.scalar(select(normalized.tables['reports'].c.snapshot)) == snapshot
        assert len(connection.execute(select(normalized.tables['dataset_cases'])).all()) == 1
        assert len(connection.execute(select(normalized.tables['generations'])).all()) == 2
        assert connection.scalar(select(normalized.tables['reports'].c.checksum)) == digest(snapshot)
        from backend.database import HumanStudy
        study = connection.execute(select(HumanStudy.__table__)).mappings().one()
        assert study['case_ids'] == ['case-1']
        assert study['sampling']['method'].startswith('legacy')


def test_unrecognized_unversioned_database_is_not_stamped(tmp_path):
    import pytest
    engine = create_engine(f'sqlite:///{tmp_path / "unrelated.db"}')
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE unrelated_user_work (id INTEGER PRIMARY KEY)'))
    with pytest.raises(RuntimeError, match='Refusing automatic adoption'):
        upgrade_database(engine, allow_legacy_adoption=True)
    assert inspect(engine).get_table_names() == ['unrelated_user_work']
