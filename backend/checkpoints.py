"""Case checkpoints validated against frozen inputs, metric contract, and raw scores."""
from sqlalchemy import select
from backend.database import MetricRecord
from backend.evaluation import METRICS, digest, metric_contract
from backend.evidence_records import record_id


def source_hash(experiment, case, side, metric):
    contract = experiment.manifest.get('metric_contract', {}).get(metric, metric_contract([metric])[metric])
    return digest({'reference': case['reference'], 'output': case[side], 'metric': contract})


def load_case(db, experiment, case):
    names = [name for name in experiment.manifest['metrics'] if name.startswith('rouge')]
    if not names:
        return None
    records = db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == experiment.id, MetricRecord.scope_case == case['id'])).all()
    mapping = {(record.side, record.metric): record for record in records}
    row = {'id': case['id'], 'tags': case.get('tags', []), 'baseline': {}, 'candidate': {}}
    for side in ['baseline', 'candidate']:
        for name in names:
            record = mapping.get((side, name))
            if not record or record.status != 'complete' or record.detail.get('source_hash') != source_hash(experiment, case, side, name):
                return None
            result = {key: record.detail.get(key) for key in ['precision', 'recall', 'f1']}
            if record.score != result['f1'] or record.detail.get('result_checksum') != digest(result):
                return None
            row[side][name] = result
    return row


def save_case(db, experiment, case, row):
    for side in ['baseline', 'candidate']:
        for name, result in row[side].items():
            key = record_id(experiment.id, name, side, case['id'])
            existing = db.get(MetricRecord, key)
            detail = {**result, 'aggregation': 'per-case', 'direction': 'higher', 'units': '0–1' if name.startswith('rouge') else 'unrescaled cosine matching', 'version': METRICS[name]['version'], 'source_hash': source_hash(experiment, case, side, name), 'result_checksum': digest(result)}
            if existing:
                if existing.score != result['f1'] or any(existing.detail.get(field) != result[field] for field in ['precision', 'recall', 'f1']):
                    raise ValueError('Recomputed scores conflict with existing immutable evidence. Restore verified records or create a new evaluation revision.')
                existing.detail = {**existing.detail, **detail}
            else:
                db.add(MetricRecord(id=key, experiment_id=experiment.id, generation_id=record_id(experiment.id, case['id'], side, experiment.manifest['seed']), metric=name, side=side, scope_case=case['id'], status='complete', score=result['f1'], detail=detail))
    db.flush()
