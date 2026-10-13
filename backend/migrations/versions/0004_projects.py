"""Preserve legacy project ownership and introduce explicit memberships."""
from alembic import op
import sqlalchemy as sa

revision = '0004_projects'
down_revision = '0003_execution_review'
branch_labels = depends_on = None


def upgrade():
    op.add_column('users', sa.Column('disabled', sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column('sessions', sa.Column('project_id', sa.String, nullable=True))
    op.create_table('projects', sa.Column('id', sa.String, primary_key=True), sa.Column('name', sa.String, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('memberships', sa.Column('project_id', sa.String, sa.ForeignKey('projects.id'), primary_key=True), sa.Column('user_id', sa.String, sa.ForeignKey('users.id'), primary_key=True), sa.Column('role', sa.String, nullable=False))
    op.create_table('login_limits', sa.Column('key', sa.String, primary_key=True), sa.Column('attempts', sa.Integer, nullable=False), sa.Column('expires', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_login_limits_expires', 'login_limits', ['expires'])
    projects = ' UNION '.join(f'SELECT project_id FROM {table}' for table in ['users', 'datasets', 'models', 'experiments', 'reports', 'artifacts'])
    op.execute(sa.text(f"INSERT INTO projects (id, name, created_at) SELECT project_id, project_id, CURRENT_TIMESTAMP FROM ({projects}) AS legacy_projects"))
    op.execute(sa.text('INSERT INTO memberships (project_id, user_id, role) SELECT project_id, id, role FROM users'))


def downgrade():
    raise RuntimeError('Project membership downgrade would discard access-control evidence; restore a verified backup instead.')
