"""Image evidence: per-case CLIP alignment and collection-only Inception/FID."""
import hashlib
import io
import os
from pathlib import Path

import numpy as np
from PIL import Image

from backend.artifact_storage import create_store, verified_download
from backend.database import Artifact
from backend.evaluation import METRICS, digest
from backend.ml_metrics import clip_contract, device, inception_contract, inception_model, score_clip, unload_models


def freeze_artifacts(db, cases, project_id, require_outputs=True):
    ids = set()
    for case in cases:
        ids.update(case.get('reference_artifacts', []))
        for side in ['baseline', 'candidate']:
            artifact_id = case.get(f'{side}_artifact')
            if artifact_id:
                ids.add(artifact_id)
            elif require_outputs:
                raise ValueError(f'Missing {side} image artifact for {case["id"]}.')
    result = {}
    for artifact_id in sorted(ids):
        artifact = db.get(Artifact, artifact_id)
        if not artifact or artifact.project_id != project_id or not artifact.media_type.startswith('image/'):
            raise ValueError('Every image must be an authorized image artifact in this project.')
        result[artifact_id] = {'sha256': artifact.sha256, 'media_type': artifact.media_type, 'size_bytes': artifact.size_bytes, 'provenance': artifact.metadata_json}
    return result


def read_image(db, artifact_id, frozen, project_id):
    artifact = db.get(Artifact, artifact_id)
    if not artifact or artifact.project_id != project_id or artifact_id not in frozen or artifact.sha256 != frozen[artifact_id]['sha256']:
        raise ValueError('Image artifact differs from its frozen authorized input.')
    store = create_store()
    if artifact.metadata_json['storage_backend'] != store.kind:
        raise ValueError('Restore the artifact storage backend before scoring.')
    with verified_download(store, artifact) as stream:
        with Image.open(stream) as source:
            return source.convert('RGB')


def cached_features(db, artifact_id, frozen, project_id, update):
    import torch
    contract = inception_contract()
    key = digest({'project': project_id, 'sha256': frozen[artifact_id]['sha256'], 'contract': contract, 'torch': torch.__version__, 'device': device()})
    root = Path(os.getenv('FEATURE_CACHE_ROOT', 'data/features'))
    root.mkdir(parents=True, exist_ok=True)
    target = root / f'{key}.npz'
    checksum = root / f'{key}.sha256'
    if target.is_file() and checksum.is_file():
        data = target.read_bytes()
        if hashlib.sha256(data).hexdigest() == checksum.read_text():
            with np.load(io.BytesIO(data), allow_pickle=False) as loaded:
                if loaded['features'].shape == (2048,) and loaded['logits'].shape == (1008,) and all(np.isfinite(loaded[k]).all() for k in ['features', 'logits']):
                    return loaded['features'].copy(), loaded['logits'].copy(), key
    update('Inception encoder / verified artifact', 60)
    image = read_image(db, artifact_id, frozen, project_id)
    pixels = np.array(image.resize((299, 299), Image.Resampling.BILINEAR), dtype=np.uint8)
    tensor = torch.from_numpy(pixels.copy()).permute(2, 0, 1).unsqueeze(0).to(device())
    with torch.inference_mode():
        features, logits = inception_model()(tensor)
    features, logits = features[0].cpu().numpy(), logits[0].cpu().numpy()
    if not np.isfinite(features).all() or not np.isfinite(logits).all():
        raise ValueError('The encoder returned non-finite features.')
    output = io.BytesIO()
    np.savez_compressed(output, features=features, logits=logits)
    data = output.getvalue()
    temporary = root / f'{key}.{os.getpid()}.tmp'
    temporary.write_bytes(data)
    temporary.replace(target)
    checksum.write_text(hashlib.sha256(data).hexdigest())
    return features, logits, key


def collection_score(name, features, references=None, seed=42):
    import torch
    if name == 'inception':
        from torch_fidelity.metric_isc import isc_features_to_metric
        result = isc_features_to_metric(torch.from_numpy(np.asarray(features)), splits=min(10, len(features)), rng_seed=seed)
        score = result['inception_score_mean']
    else:
        from torch_fidelity.metric_fid import fid_features_to_statistics, fid_statistics_to_metric
        if references is None or len(references) < 2 or len(features) < 2:
            raise ValueError('FID requires at least two generated and two real-reference images.')
        score = fid_statistics_to_metric(fid_features_to_statistics(torch.from_numpy(np.asarray(features))), fid_features_to_statistics(torch.from_numpy(np.asarray(references))), verbose=False)['frechet_inception_distance']
    if not np.isfinite(score):
        raise ValueError(f'{name} produced a non-finite result.')
    return float(score)


def collection_comparison(name, baseline, candidate, reference, seed, update, uncertainty=True):
    a = collection_score(name, baseline, reference, seed)
    b = collection_score(name, candidate, reference, seed)
    direction = -1 if name == 'fid' else 1
    delta = direction * (b - a)
    result = {'baseline': a, 'candidate': b, 'delta': delta, 'raw_delta': b - a, 'ci': None}
    if uncertainty and len(baseline) >= 20:
        groups = np.array_split(np.random.default_rng(seed).permutation(len(baseline)), 10)
        estimates = []
        for group in groups:
            update(f'{name} / paired collection jackknife', 85)
            keep = np.ones(len(baseline), dtype=bool)
            keep[group] = False
            estimates.append(direction * (collection_score(name, candidate[keep], reference, seed) - collection_score(name, baseline[keep], reference, seed)))
        se = np.sqrt((len(groups) - 1) * np.mean((np.array(estimates) - np.mean(estimates)) ** 2))
        result['ci'] = [float(delta - 1.96 * se), float(delta + 1.96 * se)]
    return result


def evaluate_images(db, experiment, cases, frozen, update):
    manifest = experiment.manifest
    names = manifest['metrics']
    seed = manifest['seed']
    per_case = [{'id': c['id'], 'tags': c.get('tags', []), 'baseline': {}, 'candidate': {}} for c in cases]
    results = {}
    if 'clipscore' in names and METRICS['clipscore']['available']:
        for index, case in enumerate(cases):
            update('CLIPScore / prompt-image alignment', 10 + int(35 * index / len(cases)))
            for side in ['baseline', 'candidate']:
                image = read_image(db, case[f'{side}_artifact'], frozen, experiment.project_id)
                score = score_clip([image], [case['input']])[0]
                if not np.isfinite(score):
                    raise ValueError('CLIPScore returned a non-finite result.')
                per_case[index][side]['clipscore'] = {'score': score}
        a = np.array([row['baseline']['clipscore']['score'] for row in per_case])
        b = np.array([row['candidate']['clipscore']['score'] for row in per_case])
        samples = np.random.default_rng(seed).integers(0, len(cases), (250, len(cases)))
        results['clipscore'] = {**METRICS['clipscore'], 'status': 'complete', 'baseline': float(a.mean()), 'candidate': float(b.mean()), 'delta': float((b - a).mean()), 'ci': np.percentile((b - a)[samples].mean(axis=1), [2.5, 97.5]).tolist(), 'count': len(cases), 'configuration': clip_contract()}
        unload_models()
    selected = [name for name in names if name in ['fid', 'inception'] and METRICS[name]['available']]
    collections = {}
    reference_ids = sorted({artifact for case in cases for artifact in case.get('reference_artifacts', [])})
    if selected:
        for side in ['baseline', 'candidate', 'reference']:
            ids = reference_ids if side == 'reference' else [c[f'{side}_artifact'] for c in cases]
            if side == 'reference' and 'fid' not in selected:
                continue
            encoded = [cached_features(db, artifact, frozen, experiment.project_id, update) for artifact in ids]
            collections[side] = {'ids': ids, 'features': np.array([v[0] for v in encoded]), 'logits': np.array([v[1] for v in encoded]), 'feature_keys': [v[2] for v in encoded], 'unique': len({frozen[k]['sha256'] for k in ids})}
        unload_models()
    for name in selected:
        references = collections.get('reference', {}).get('features')
        if name == 'fid' and (references is None or len(references) < 2):
            results[name] = {**METRICS[name], 'status': 'failed', 'reason': 'FID requires at least two real-reference artifacts.', 'count': len(cases), 'reference_count': len(reference_ids)}
            continue
        minimum = 2049 if name == 'fid' else 100
        suitable = min(collections[s]['unique'] for s in ['baseline', 'candidate']) >= minimum
        if name == 'fid':
            declaration = manifest.get('reference_collection', {})
            suitable = suitable and collections['reference']['unique'] >= minimum and declaration.get('real_images') is True and bool(declaration.get('suitability'))
        feature = 'features' if name == 'fid' else 'logits'
        comparison = collection_comparison(name, collections['baseline'][feature], collections['candidate'][feature], references, seed, update, uncertainty=suitable)
        results[name] = {**METRICS[name], **comparison, 'status': 'complete', 'count': len(cases), 'reference_count': len(reference_ids) if name == 'fid' else 0, 'decision_grade': bool(suitable), 'limitation': f'Requires at least {minimum} unique images per generated collection' + (' and real reference collection, with documented suitability.' if name == 'fid' else '; Inception ImageNet classes may not represent this domain.'), 'configuration': inception_contract()}
    for name in names:
        if name not in results:
            results[name] = {**METRICS[name], 'status': 'unsupported'}
    slices = []
    for tag in sorted({t for c in cases for t in c.get('tags', [])}):
        indices = [i for i, c in enumerate(cases) if tag in c.get('tags', [])]
        measured = {}
        for name in names:
            if results[name]['status'] != 'complete':
                continue
            if name == 'clipscore':
                a, b = [float(np.mean([per_case[i][side][name]['score'] for i in indices])) for side in ['baseline', 'candidate']]
                measured[name] = {'baseline': a, 'candidate': b, 'delta': b - a}
            elif len(indices) >= 2:
                key = 'features' if name == 'fid' else 'logits'
                measured[name] = collection_comparison(name, collections['baseline'][key][indices], collections['candidate'][key][indices], collections.get('reference', {}).get('features'), seed, update, uncertainty=False)
        slices.append({'name': tag, 'count': len(indices), 'metrics': measured})
    return {'metrics': results, 'cases': per_case, 'slices': slices, 'coverage': {'matched': len(cases), 'total': len(cases)}, 'collections': {side: {k: v for k, v in value.items() if k not in ['features', 'logits']} for side, value in collections.items()}, 'uncertainty': {'case': 'CLIPScore: 250 paired percentile bootstrap resamples', 'collection': inception_contract()['uncertainty'], 'limitation': 'Collection intervals are conditional on the frozen reference collection; small collections have no decision-grade interval.'}, 'environment': {'device': device(), 'numpy': np.__version__}}
