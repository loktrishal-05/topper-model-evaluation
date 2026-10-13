"""Preserve review access for assignments created before explicit human studies."""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from alembic import op
import sqlalchemy as sa

revision = '0006_legacy_studies'
down_revision = '0005_resources'
branch_labels = depends_on = None


def upgrade():
    connection = op.get_bind()
    experiments = sa.table('experiments', sa.column('id', sa.String), sa.column('manifest', sa.JSON))
    ratings = sa.table('ratings', sa.column('experiment_id', sa.String))
    studies = sa.table('human_studies', sa.column('id', sa.String), sa.column('experiment_id', sa.String), sa.column('rubric', sa.JSON), sa.column('sampling', sa.JSON), sa.column('case_ids', sa.JSON), sa.column('checksum', sa.String), sa.column('created_at', sa.DateTime(timezone=True)))
    query = sa.select(experiments).where(experiments.c.id.in_(sa.select(ratings.c.experiment_id)), ~experiments.c.id.in_(sa.select(studies.c.experiment_id)))
    for row in connection.execute(query).mappings().all():
        manifest = row['manifest']
        cases = [case['id'] for case in manifest['cases']]
        rubric = {'version': 'faithfulness-clarity-v1', 'faithfulness': 'Does the output preserve supported facts without adding unsupported claims?', 'clarity': 'Is the output clear, coherent, and easy to understand?', 'anchors': {'1': 'Major problems', '2': 'Several problems', '3': 'Acceptable with issues', '4': 'Minor issues', '5': 'No observed issues'}}
        if manifest.get('dataset', {}).get('task') == 'text-to-image':
            rubric.update(version='image-alignment-quality-v1', faithfulness='Does the image follow the prompt and preserve its requested objects and relationships?', clarity='Is the image visually coherent and free of distracting artifacts?')
        sampling = {'method': 'legacy all-case eligibility preserved during migration', 'population': len(cases), 'budget': len(cases), 'estimate': 'Historical assignments were not a predeclared stratified sample. Original judgments and reports are unchanged.'}
        checksum = hashlib.sha256(json.dumps({'rubric': rubric, 'sampling': sampling, 'case_ids': cases}, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        connection.execute(studies.insert().values(id=str(uuid4()), experiment_id=row['id'], rubric=rubric, sampling=sampling, case_ids=cases, checksum=checksum, created_at=datetime.now(timezone.utc)))


def downgrade():
    # Preserved human evidence must not be removed by a schema downgrade.
    pass
