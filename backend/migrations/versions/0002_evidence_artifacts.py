"""Normalized evidence and artifact metadata; preserve frozen JSON snapshots."""
from alembic import op

from backend.migrations.normalized_schema import TABLE_NAMES, metadata

revision = '0002_evidence_artifacts'
down_revision = '0001_legacy'
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(op.get_bind(), tables=[metadata.tables[name] for name in TABLE_NAMES])
    from backend.migrations.backfill_v2 import backfill
    backfill(op.get_bind())


def downgrade():
    metadata.drop_all(op.get_bind(), tables=[metadata.tables[name] for name in reversed(TABLE_NAMES)])
