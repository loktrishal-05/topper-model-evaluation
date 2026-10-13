"""Immutable v1 schema snapshot. Never import current ORM metadata in a revision."""
import sqlalchemy as sa

metadata = sa.MetaData()
TABLE_NAMES = ('users', 'sessions', 'datasets', 'models', 'experiments', 'jobs', 'ratings', 'failures', 'reports', 'audit_events')


def col(name, kind=sa.String, nullable=False, **kwargs):
    return sa.Column(name, kind, nullable=nullable, **kwargs)


def fk(name, target, nullable=False, **kwargs):
    return sa.Column(name, sa.String, sa.ForeignKey(target), nullable=nullable, **kwargs)


sa.Table('users', metadata, col('id', primary_key=True), col('email', unique=True), col('name'), col('password'), col('role'), col('project_id'))
sa.Table('sessions', metadata, col('token_hash', primary_key=True), fk('user_id', 'users.id'), col('expires', sa.DateTime(timezone=True)))
sa.Table('datasets', metadata, col('id', primary_key=True), col('project_id'), col('name'), col('task'), col('version', sa.Integer), col('checksum'), col('cases', sa.JSON), col('health', sa.JSON), col('synthetic', sa.Boolean), col('created_at', sa.DateTime(timezone=True)))
sa.Table('models', metadata, col('id', primary_key=True), col('project_id'), col('name'), col('provider'), col('revision'), col('config', sa.JSON), col('created_at', sa.DateTime(timezone=True)))
sa.Table('experiments', metadata, col('id', primary_key=True), col('project_id'), col('name'), fk('dataset_id', 'datasets.id'), col('manifest', sa.JSON), col('status'), col('results', sa.JSON), col('created_at', sa.DateTime(timezone=True)))
sa.Table('jobs', metadata, col('id', primary_key=True), fk('experiment_id', 'experiments.id', unique=True), col('status'), col('stage'), col('progress', sa.Integer), col('attempts', sa.Integer), col('cancelled', sa.Boolean), col('error', sa.Text, nullable=True), col('logs', sa.JSON), col('created_at', sa.DateTime(timezone=True)))
sa.Table('ratings', metadata, col('id', primary_key=True), fk('experiment_id', 'experiments.id'), col('case_id'), fk('reviewer_id', 'users.id'), col('presentation', sa.JSON), col('choice'), col('scores', sa.JSON), col('note', sa.Text), col('submitted', sa.Boolean), col('created_at', sa.DateTime(timezone=True)), sa.UniqueConstraint('experiment_id', 'case_id', 'reviewer_id'))
sa.Table('failures', metadata, col('id', primary_key=True), fk('experiment_id', 'experiments.id'), col('case_id'), col('category'), col('severity'), col('evidence', sa.Text), col('resolved', sa.Boolean), col('created_at', sa.DateTime(timezone=True)))
sa.Table('reports', metadata, col('id', primary_key=True), col('project_id'), fk('experiment_id', 'experiments.id'), col('snapshot', sa.JSON), col('checksum'), col('created_at', sa.DateTime(timezone=True)))
sa.Table('audit_events', metadata, col('id', primary_key=True), col('project_id'), col('actor'), col('action'), col('detail', sa.Text), col('created_at', sa.DateTime(timezone=True)))
