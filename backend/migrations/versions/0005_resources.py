"""Shared heavy-task capacity fencing."""
from alembic import op
import sqlalchemy as sa

revision = '0005_resources'
down_revision = '0004_projects'
branch_labels = depends_on = None


def upgrade():
    op.add_column('job_leases', sa.Column('resource_name', sa.String, nullable=True))
    op.create_table('resource_leases', sa.Column('name', sa.String, primary_key=True), sa.Column('owner_token', sa.String), sa.Column('expires_at', sa.DateTime(timezone=True)))


def downgrade():
    op.drop_column('job_leases', 'resource_name')
    op.drop_table('resource_leases')
