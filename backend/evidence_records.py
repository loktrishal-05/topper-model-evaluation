"""Normalized immutable evidence. Legacy JSON stays as a compatible snapshot cache."""
from sqlalchemy import select
from backend.database import Dataset, DatasetCase, Experiment, Generation, MetricRecord
from backend.evaluation import digest


def record_id(*parts):
    return digest(list(parts))


def sync_dataset(db, dataset):
    existing = set(db.scalars(select(DatasetCase.external_id).where(DatasetCase.dataset_id == dataset.id)))
    for position, case in enumerate(dataset.cases):
        if case['id'] in existing:
            continue
        content = {key: case[key] for key in ['id', 'input', 'reference', 'tags']}
        db.add(DatasetCase(id=record_id(dataset.id, case['id']), dataset_id=dataset.id, external_id=case['id'], position=position, input=case['input'], reference=case['reference'], tags=case.get('tags', []), checksum=digest(content)))
    db.flush()


def sync_generations(db, experiment):
    dataset = db.get(Dataset, experiment.dataset_id)
    sync_dataset(db, dataset)
    existing = set(db.scalars(select(Generation.id).where(Generation.experiment_id == experiment.id)))
    for case in experiment.manifest['cases']:
        for side in ['baseline', 'candidate']:
            key = record_id(experiment.id, case['id'], side, experiment.manifest['seed'])
            if key in existing:
                continue
            if experiment.manifest.get('output_source') == 'generate':
                continue
            output = case.get(f'{side}_artifact') if dataset.task == 'text-to-image' else case[side]
            db.add(Generation(id=key, experiment_id=experiment.id, case_id=record_id(dataset.id, case['id']), model_id=experiment.manifest[side]['id'], side=side, seed=experiment.manifest['seed'], output=output, checksum=digest(output), provenance={'source': 'imported artifact' if dataset.task == 'text-to-image' else 'imported', 'manifest_checksum': experiment.manifest['checksum'], 'model_revision': experiment.manifest[side]['revision']}))
    db.flush()


def sync_metrics(db, experiment):
    existing = set(db.scalars(select(MetricRecord.id).where(MetricRecord.experiment_id == experiment.id)))
    for metric, result in experiment.results.get('metrics', {}).items():
        for side in ['baseline', 'candidate']:
            key = record_id(experiment.id, metric, side, '')
            if key not in existing:
                db.add(MetricRecord(id=key, experiment_id=experiment.id, metric=metric, side=side, scope_case='', status=result['status'], score=result.get(side), detail={k: v for k, v in result.items() if k not in ['baseline', 'candidate']}, generation_id=None))
    for case in experiment.results.get('cases', []):
        for side in ['baseline', 'candidate']:
            for metric, result in case[side].items():
                key = record_id(experiment.id, metric, side, case['id'])
                if key not in existing:
                    db.add(MetricRecord(id=key, experiment_id=experiment.id, generation_id=record_id(experiment.id, case['id'], side, experiment.manifest['seed']), metric=metric, side=side, scope_case=case['id'], status='complete', score=result.get('f1', result.get('score')), detail={**result, 'aggregation': 'per-case', 'direction': 'higher', 'units': experiment.results['metrics'][metric].get('scale'), 'version': experiment.results['metrics'][metric]['version']}))
    db.flush()


def backfill_all(db):
    for dataset in db.scalars(select(Dataset)):
        sync_dataset(db, dataset)
    for experiment in db.scalars(select(Experiment)):
        sync_generations(db, experiment)
        sync_metrics(db, experiment)


def materialized_cases(db, experiment):
    cases = [dict(case) for case in experiment.manifest['cases']]
    if experiment.manifest.get('output_source') != 'generate':
        return cases
    image = experiment.manifest['dataset']['task'] == 'text-to-image'
    for case in cases:
        for side in ['baseline', 'candidate']:
            generation = db.get(Generation, record_id(experiment.id, case['id'], side, experiment.manifest['seed']))
            if generation:
                if generation.checksum != digest(generation.output) or generation.provenance['manifest_checksum'] != experiment.manifest['checksum']:
                    raise ValueError('Persisted generation integrity check failed.')
                case[f'{side}_artifact' if image else side] = generation.output
    return cases
