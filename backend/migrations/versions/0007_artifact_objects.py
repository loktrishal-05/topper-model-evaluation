"""Persist bounded private artifacts in the application database when selected."""
from alembic import op
import sqlalchemy as sa

revision = '0007_artifact_objects'
down_revision = '0006_legacy_studies'
branch_labels = depends_on = None


def upgrade():
    op.create_table('artifact_objects', sa.Column('storage_key', sa.String, primary_key=True), sa.Column('content', sa.LargeBinary, nullable=False))


def downgrade():
    raise RuntimeError('Artifact objects contain private evidence. Back up and explicitly migrate objects before downgrading.')
