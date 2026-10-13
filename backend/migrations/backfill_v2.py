"""Frozen revision-0002 backfill; independent of future ORM/model changes."""
import hashlib
import json
from sqlalchemy import select
from backend.migrations.normalized_schema import metadata


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def backfill(connection):
    cases_table = metadata.tables['dataset_cases']
    generation_table = metadata.tables['generations']
    metric_table = metadata.tables['metric_records']
    existing_cases = set(connection.scalars(select(cases_table.c.id)))
    existing_generations = set(connection.scalars(select(generation_table.c.id)))
    existing_metrics = set(connection.scalars(select(metric_table.c.id)))
    for dataset in connection.execute(select(metadata.tables['datasets'])).mappings():
        for position, case in enumerate(dataset['cases']):
            key = digest([dataset['id'], case['id']])
            if key not in existing_cases:
                content = {k: case[k] for k in ['id', 'input', 'reference', 'tags']}
                connection.execute(cases_table.insert().values(id=key, dataset_id=dataset['id'], external_id=case['id'], position=position, input=case['input'], reference=case['reference'], tags=case.get('tags', []), checksum=digest(content)))
    for experiment in connection.execute(select(metadata.tables['experiments'])).mappings():
        manifest = experiment['manifest']
        for case in manifest['cases']:
            for side in ['baseline', 'candidate']:
                key = digest([experiment['id'], case['id'], side, manifest['seed']])
                if key not in existing_generations:
                    connection.execute(generation_table.insert().values(id=key, experiment_id=experiment['id'], case_id=digest([experiment['dataset_id'], case['id']]), model_id=manifest[side]['id'], side=side, seed=manifest['seed'], output=case[side], checksum=digest(case[side]), provenance={'source': 'imported', 'manifest_checksum': manifest['checksum'], 'model_revision': manifest[side]['revision']}))
        results = experiment['results']
        for metric, result in results.get('metrics', {}).items():
            for side in ['baseline', 'candidate']:
                key = digest([experiment['id'], metric, side, ''])
                if key not in existing_metrics:
                    connection.execute(metric_table.insert().values(id=key, experiment_id=experiment['id'], generation_id=None, metric=metric, side=side, scope_case='', status=result['status'], score=result.get(side), detail={k: v for k, v in result.items() if k not in ['baseline', 'candidate']}))
        for case in results.get('cases', []):
            for side in ['baseline', 'candidate']:
                for metric, result in case[side].items():
                    key = digest([experiment['id'], metric, side, case['id']])
                    if key not in existing_metrics:
                        connection.execute(metric_table.insert().values(id=key, experiment_id=experiment['id'], generation_id=digest([experiment['id'], case['id'], side, manifest['seed']]), metric=metric, side=side, scope_case=case['id'], status='complete', score=result['f1'], detail={'precision': result['precision'], 'recall': result['recall'], 'f1': result['f1'], 'aggregation': 'per-case', 'direction': 'higher', 'units': '0–1', 'version': results['metrics'][metric]['version']}))
