"""Explicit migration upgrades and conservative adoption of the original pilot."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect

from backend.migrations.legacy_schema import TABLE_NAMES, metadata
from backend.migrations.normalized_schema import TABLE_NAMES as NORMALIZED_NAMES, metadata as normalized_metadata

HEAD = '0007_artifact_objects'


def configuration(connection):
    config = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    config.attributes['connection'] = connection
    return config


def validate_legacy(connection):
    inspector = inspect(connection)
    found = set(inspector.get_table_names()) - {'alembic_version'}
    if found not in [set(TABLE_NAMES), set(TABLE_NAMES) | set(NORMALIZED_NAMES)]:
        raise RuntimeError('Unversioned database does not match the original TOPPER schema. Refusing automatic adoption.')
    for name in found:
        expected = normalized_metadata.tables[name] if name in NORMALIZED_NAMES else metadata.tables[name]
        actual = {column['name']: column for column in inspector.get_columns(name)}
        if set(actual) != set(expected.columns.keys()):
            raise RuntimeError(f'Legacy schema mismatch in {name}: columns differ.')
        for column in expected.columns:
            observed = actual[column.name]
            if bool(observed['nullable']) != column.nullable or observed['type']._type_affinity is not column.type._type_affinity:
                raise RuntimeError(f'Legacy schema mismatch in {name}.{column.name}: type/nullability differs.')
        primary = inspector.get_pk_constraint(name)['constrained_columns']
        if set(primary) != {column.name for column in expected.primary_key}:
            raise RuntimeError(f'Legacy schema mismatch in {name}: primary key differs.')
        from sqlalchemy import UniqueConstraint
        expected_unique = {tuple(sorted(column.name for column in constraint.columns)) for constraint in expected.constraints if isinstance(constraint, UniqueConstraint)}
        observed_unique = {tuple(sorted(constraint['column_names'])) for constraint in inspector.get_unique_constraints(name)}
        if expected_unique != observed_unique:
            raise RuntimeError(f'Legacy schema mismatch in {name}: uniqueness constraints differ.')
        expected_foreign = {(tuple(column.name for column in constraint.columns), tuple(element.column.table.name for element in constraint.elements), tuple(element.column.name for element in constraint.elements)) for constraint in expected.foreign_key_constraints}
        observed_foreign = {(tuple(constraint['constrained_columns']), tuple([constraint['referred_table']] * len(constraint['referred_columns'])), tuple(constraint['referred_columns'])) for constraint in inspector.get_foreign_keys(name)}
        if expected_foreign != observed_foreign:
            raise RuntimeError(f'Legacy schema mismatch in {name}: foreign keys differ.')


def upgrade_database(engine, allow_legacy_adoption=False):
    with engine.begin() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
        existing = set(inspect(connection).get_table_names()) - {'alembic_version'}
        if current is None and existing:
            if not allow_legacy_adoption:
                raise RuntimeError('Existing unversioned database needs explicit legacy adoption. Back it up, then run scripts/migrate.py --adopt-legacy.')
            validate_legacy(connection)
            command.stamp(configuration(connection), '0001_legacy')
        command.upgrade(configuration(connection), 'head')


def require_current_schema(engine):
    with engine.connect() as connection:
        if MigrationContext.configure(connection).get_current_revision() != HEAD:
            raise RuntimeError('Database migration required. Run python scripts/migrate.py before starting the production API.')
