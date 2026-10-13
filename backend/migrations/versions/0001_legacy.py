"""Original pilot schema; safe baseline for validated legacy adoption."""
from alembic import op
from backend.migrations.legacy_schema import TABLE_NAMES, metadata

revision = '0001_legacy'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(op.get_bind(), tables=[metadata.tables[name] for name in TABLE_NAMES])


def downgrade():
    metadata.drop_all(op.get_bind(), tables=[metadata.tables[name] for name in reversed(TABLE_NAMES)])
