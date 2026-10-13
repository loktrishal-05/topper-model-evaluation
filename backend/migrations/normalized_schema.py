"""Immutable v2 schema snapshot, including its legacy FK targets."""
import sqlalchemy as sa
from backend.migrations.legacy_schema import metadata as legacy

metadata = sa.MetaData()
for table in legacy.tables.values():
    table.to_metadata(metadata)

TABLE_NAMES = ('dataset_cases', 'generations', 'metric_records', 'artifacts')


def col(name, kind=sa.String, nullable=False, **kwargs):
    return sa.Column(name, kind, nullable=nullable, **kwargs)


def fk(name, target, nullable=False, **kwargs):
    return sa.Column(name, sa.String, sa.ForeignKey(target), nullable=nullable, **kwargs)


sa.Table('dataset_cases', metadata, col('id', primary_key=True), fk('dataset_id', 'datasets.id', index=True), col('external_id'), col('position', sa.Integer), col('input', sa.Text), col('reference', sa.Text), col('tags', sa.JSON), col('checksum'), sa.UniqueConstraint('dataset_id', 'external_id'))
sa.Table('generations', metadata, col('id', primary_key=True), fk('experiment_id', 'experiments.id', index=True), fk('case_id', 'dataset_cases.id'), fk('model_id', 'models.id'), col('side'), col('seed', sa.Integer), col('output', sa.Text), col('checksum'), col('provenance', sa.JSON), sa.UniqueConstraint('experiment_id', 'case_id', 'side', 'seed'))
sa.Table('metric_records', metadata, col('id', primary_key=True), fk('experiment_id', 'experiments.id', index=True), fk('generation_id', 'generations.id', nullable=True), col('metric'), col('side'), col('scope_case'), col('status'), col('score', sa.Float, nullable=True), col('detail', sa.JSON), sa.UniqueConstraint('experiment_id', 'metric', 'side', 'scope_case'))
sa.Table('artifacts', metadata, col('id', primary_key=True), col('project_id', index=True), fk('owner_id', 'users.id'), fk('experiment_id', 'experiments.id', nullable=True), col('filename'), col('storage_key', unique=True), col('sha256'), col('media_type'), col('size_bytes', sa.Integer), col('metadata_json', sa.JSON), col('created_at', sa.DateTime(timezone=True)))
