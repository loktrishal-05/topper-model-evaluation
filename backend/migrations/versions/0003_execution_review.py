"""Worker fencing and append-only human decision governance."""
from alembic import op
import sqlalchemy as sa

revision = '0003_execution_review'
down_revision = '0002_evidence_artifacts'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('job_leases', sa.Column('job_id', sa.String, sa.ForeignKey('jobs.id'), primary_key=True), sa.Column('owner_token', sa.String), sa.Column('expires_at', sa.DateTime(timezone=True)), sa.Column('dispatched_at', sa.DateTime(timezone=True)))
    op.create_table('human_studies', sa.Column('id', sa.String, primary_key=True), sa.Column('experiment_id', sa.String, sa.ForeignKey('experiments.id'), nullable=False, unique=True), sa.Column('rubric', sa.JSON, nullable=False), sa.Column('sampling', sa.JSON, nullable=False), sa.Column('case_ids', sa.JSON, nullable=False), sa.Column('checksum', sa.String, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_table('rating_corrections', sa.Column('id', sa.String, primary_key=True), sa.Column('rating_id', sa.String, sa.ForeignKey('ratings.id'), nullable=False), sa.Column('revision', sa.Integer, nullable=False), sa.Column('choice', sa.String, nullable=False), sa.Column('scores', sa.JSON, nullable=False), sa.Column('note', sa.Text, nullable=False), sa.Column('reason', sa.Text, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint('rating_id', 'revision'))
    op.create_index('ix_rating_corrections_rating_id', 'rating_corrections', ['rating_id'])
    op.create_table('adjudications', sa.Column('id', sa.String, primary_key=True), sa.Column('experiment_id', sa.String, sa.ForeignKey('experiments.id'), nullable=False), sa.Column('case_id', sa.String, nullable=False), sa.Column('adjudicator_id', sa.String, sa.ForeignKey('users.id'), nullable=False), sa.Column('evidence_checksum', sa.String, nullable=False), sa.Column('choice', sa.String, nullable=False), sa.Column('reason', sa.Text, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint('experiment_id', 'case_id', 'evidence_checksum'))
    op.create_index('ix_adjudications_experiment_id', 'adjudications', ['experiment_id'])
    op.create_table('gate_exceptions', sa.Column('id', sa.String, primary_key=True), sa.Column('experiment_id', sa.String, sa.ForeignKey('experiments.id'), nullable=False), sa.Column('approver_id', sa.String, sa.ForeignKey('users.id'), nullable=False), sa.Column('check_name', sa.String, nullable=False), sa.Column('reason', sa.Text, nullable=False), sa.Column('policy_checksum', sa.String, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint('experiment_id', 'check_name', 'policy_checksum'))
    op.create_index('ix_gate_exceptions_experiment_id', 'gate_exceptions', ['experiment_id'])
    op.execute(sa.text('INSERT INTO job_leases (job_id) SELECT id FROM jobs'))


def downgrade():
    for name in ['gate_exceptions', 'adjudications', 'rating_corrections', 'human_studies', 'job_leases']:
        op.drop_table(name)
