"""Actual CPU metrics, paired uncertainty, and conservative release decisions."""
import hashlib
import json
import platform
import re
from collections import Counter
from importlib.metadata import version

import numpy as np
from rouge_score import rouge_scorer
from sacrebleu.metrics import BLEU
from backend.ml_metrics import bert_contract, capability, clip_contract, inception_contract, score_bert

METRICS = {
    'bleu': {'name': 'BLEU', 'scale': '0–100', 'direction': 'higher', 'level': 'corpus', 'available': True, 'version': version('sacrebleu')},
    'rouge1': {'name': 'ROUGE-1', 'scale': '0–1 F1', 'direction': 'higher', 'level': 'case', 'available': True, 'version': version('rouge-score')},
    'rouge2': {'name': 'ROUGE-2', 'scale': '0–1 F1', 'direction': 'higher', 'level': 'case', 'available': True, 'version': version('rouge-score')},
    'rougeL': {'name': 'ROUGE-L', 'scale': '0–1 F1', 'direction': 'higher', 'level': 'case', 'available': True, 'version': version('rouge-score')},
    'bertscore': {'name': 'BERTScore', 'available': False, 'level': 'case', 'direction': 'higher', 'reason': 'Requires the optional bert-score package and a pinned encoder checkpoint.'},
    'clipscore': {'name': 'CLIPScore', 'available': False, 'level': 'case', 'direction': 'higher', 'reason': 'Image adapter and pinned CLIP checkpoint are not configured.'},
    'fid': {'name': 'FID', 'available': False, 'level': 'collection', 'direction': 'lower', 'reason': 'Requires real reference images and a validated feature pipeline.'},
    'inception': {'name': 'Inception Score', 'available': False, 'level': 'collection', 'direction': 'higher', 'reason': 'Requires image artifacts and a pinned Inception checkpoint.'},
}
if capability('bertscore'):
    METRICS['bertscore'] = {'name': 'BERTScore', 'scale': 'cosine F1 [-1,1], unrescaled', 'available': True, 'level': 'case', 'direction': 'higher', 'version': version('bert-score'), 'encoder': bert_contract()}
for key, scale in [('clipscore', '0–2.5 alignment'), ('fid', 'Fréchet distance'), ('inception', 'exp(KL), unbounded')]:
    if capability(key):
        METRICS[key] = {**METRICS[key], 'available': True, 'scale': scale, 'version': version('transformers' if key == 'clipscore' else 'torch-fidelity')}
        METRICS[key].pop('reason', None)


def metric_contract(names):
    settings = {
        'bleu': {'tokenize': '13a', 'smooth_method': 'exp', 'effective_order': False, 'aggregation': 'corpus', 'references': 'single'},
        'rouge1': {'use_stemmer': True, 'aggregation': 'mean per-case F1', 'retain': ['precision', 'recall', 'f1'], 'references': 'single'},
        'rouge2': {'use_stemmer': True, 'aggregation': 'mean per-case F1', 'retain': ['precision', 'recall', 'f1'], 'references': 'single'},
        'rougeL': {'use_stemmer': True, 'aggregation': 'mean per-case F1', 'retain': ['precision', 'recall', 'f1'], 'references': 'single'},
        'bertscore': bert_contract() if METRICS['bertscore']['available'] else {},
        'clipscore': clip_contract(),
        'fid': inception_contract(),
        'inception': inception_contract(),
    }
    return {name: {**METRICS[name], 'settings': settings.get(name, {})} for name in names}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def dataset_health(cases):
    inputs = Counter(re.sub(r'\s+', ' ', c['input'].strip().lower()) for c in cases)
    slices = Counter(tag for c in cases for tag in c.get('tags', []))
    warnings = []
    duplicates = sum(n - 1 for n in inputs.values())
    if duplicates:
        warnings.append(f'{duplicates} duplicate inputs may over-weight repeated examples.')
    if len(cases) < 30:
        warnings.append('Fewer than 30 cases: this is a smoke benchmark, not decision-grade evidence.')
    small = [tag for tag, count in slices.items() if count < 5]
    if small:
        warnings.append('Sparse slices (<5 cases): ' + ', '.join(small))
    return {'count': len(cases), 'duplicate_inputs': duplicates, 'slices': dict(slices), 'warnings': warnings}


def evaluate(cases, metric_names, seed, update, load_case=None, save_case=None):
    scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=True)
    per_case = []
    semantic = {}
    if 'bertscore' in metric_names and METRICS['bertscore']['available']:
        for side in ['baseline', 'candidate']:
            semantic[side] = []
            for start in range(0, len(cases), 8):
                batch = cases[start:start + 8]
                update('BERTScore · pinned encoder batch', 5)
                semantic[side].extend(score_bert([case[side] for case in batch], [case['reference'] for case in batch]))
    for index, case in enumerate(cases):
        row = load_case(case) if load_case else None
        if row is None:
            row = {'id': case['id'], 'tags': case.get('tags', []), 'baseline': {}, 'candidate': {}}
            for side in ['baseline', 'candidate']:
                scores = scorer.score(case['reference'], case[side])
                row[side] = {key: {'precision': score.precision, 'recall': score.recall, 'f1': score.fmeasure} for key, score in scores.items() if key in metric_names}
        if semantic:
            for side in ['baseline', 'candidate']:
                row[side]['bertscore'] = semantic[side][index]
        if save_case:
            save_case(case, row)
        per_case.append(row)
        update('Score cases', 10 + int(50 * (index + 1) / len(cases)))

    refs = [c['reference'] for c in cases]
    bleu = BLEU(tokenize='13a', smooth_method='exp', effective_order=False)
    aggregate = {}
    rng = np.random.default_rng(seed)
    samples = [rng.integers(0, len(cases), len(cases)) for _ in range(250)]
    for key in metric_names:
        metadata = METRICS[key]
        if not metadata['available']:
            aggregate[key] = {**metadata, 'status': 'unsupported'}
            continue
        values = {}
        for side in ['baseline', 'candidate']:
            if key == 'bleu':
                values[side] = bleu.corpus_score([c[side] for c in cases], [refs]).score
            else:
                values[side] = float(np.mean([row[side][key]['f1'] for row in per_case]))
        deltas = []
        for sample_index, indices in enumerate(samples):
            if key == 'bleu':
                sampled_refs = [refs[i] for i in indices]
                a = bleu.corpus_score([cases[i]['baseline'] for i in indices], [sampled_refs]).score
                b = bleu.corpus_score([cases[i]['candidate'] for i in indices], [sampled_refs]).score
            else:
                a = float(np.mean([per_case[i]['baseline'][key]['f1'] for i in indices]))
                b = float(np.mean([per_case[i]['candidate'][key]['f1'] for i in indices]))
            deltas.append(b - a)
            if sample_index % 25 == 0:
                update('Paired bootstrap · 250 resamples', 65 + int(25 * sample_index / 250))
        aggregate[key] = {**metadata, **values, 'status': 'complete', 'delta': values['candidate'] - values['baseline'], 'ci': [float(x) for x in np.percentile(deltas, [2.5, 97.5])], 'count': len(cases)}
        if key == 'bleu':
            aggregate[key]['signature'] = str(bleu.get_signature())

    slices = []
    for tag in sorted({tag for c in cases for tag in c.get('tags', [])}):
        indices = [i for i, c in enumerate(cases) if tag in c.get('tags', [])]
        scores = {}
        for key in metric_names:
            if not METRICS[key]['available']:
                continue
            if key == 'bleu':
                ref = [[cases[i]['reference'] for i in indices]]
                a = bleu.corpus_score([cases[i]['baseline'] for i in indices], ref).score
                b = bleu.corpus_score([cases[i]['candidate'] for i in indices], ref).score
            else:
                a = float(np.mean([per_case[i]['baseline'][key]['f1'] for i in indices]))
                b = float(np.mean([per_case[i]['candidate'][key]['f1'] for i in indices]))
            scores[key] = {'baseline': a, 'candidate': b, 'delta': b - a}
        slices.append({'name': tag, 'count': len(indices), 'metrics': scores})
    return {'metrics': aggregate, 'cases': per_case, 'slices': slices, 'coverage': {'matched': len(cases), 'total': len(cases)}, 'uncertainty': {'method': 'paired percentile bootstrap', 'resamples': 250, 'seed': seed, 'level': 0.95}, 'environment': {'python': platform.python_version(), 'sacrebleu': version('sacrebleu'), 'rouge-score': version('rouge-score'), 'numpy': version('numpy')}}


def decision(experiment, ratings, failures, policy=None):
    policy = policy or experiment.manifest['gates']
    results = experiment.results
    checks = []

    def check(name, passed, detail):
        checks.append({'name': name, 'status': 'PASS' if passed else 'FAIL', 'detail': detail})

    check('Execution complete', experiment.status == 'complete', f'Execution status: {experiment.status}')
    count = results.get('coverage', {}).get('matched', 0)
    check('Minimum sample', count >= policy['min_cases'], f'{count} matched cases; {policy["min_cases"]} required.')
    for key in experiment.manifest['metrics']:
        metric = results.get('metrics', {}).get(key, {})
        check(f'{METRICS[key]["name"]} evidence', metric.get('status') == 'complete', 'Measured and versioned.' if metric.get('status') == 'complete' else metric.get('reason', 'Required result is missing.'))
    quality = results.get('metrics', {}).get(policy['quality_metric'], {})
    delta = quality.get('delta')
    for key in experiment.manifest['metrics']:
        metric = results.get('metrics', {}).get(key, {})
        if key in ['fid', 'inception']:
            check(f'{METRICS[key]["name"]} collection suitability', metric.get('decision_grade') is True, metric.get('limitation', 'Collection suitability has not been established.'))
    check('Practical improvement', delta is not None and delta >= policy['min_delta'], f'{policy["quality_metric"]} delta {delta if delta is not None else "missing"}; minimum {policy["min_delta"]}.')
    if policy.get('require_ci'):
        lower = (quality.get('ci') or [None])[0]
        check('Required uncertainty evidence', lower is not None, 'Measured interval is required and cannot be waived.')
        check('Uncertainty floor', lower is not None and lower >= policy['min_delta'], f'95% paired CI lower bound: {lower}.')
    for tag in policy.get('protected_slices', []):
        section = next((s for s in results.get('slices', []) if s['name'] == tag), None)
        value = section and section['metrics'].get(policy['quality_metric'], {}).get('delta')
        check(f'Protected slice evidence: {tag}', value is not None, 'Protected-slice measurement is required and cannot be waived.')
        check(f'Protected slice: {tag}', value is not None and value >= 0, f'Delta: {value}; regression is not allowed.')
    critical = sum(f.severity == 'critical' and not f.resolved for f in failures)
    check('Critical failure veto', critical == 0, f'{critical} unresolved critical failures.')
    submitted = [r for r in ratings if r.submitted]
    reviewers = {r.reviewer_id for r in submitted}
    check('Independent reviewers', len(reviewers) >= policy['min_reviewers'], f'{len(reviewers)} reviewers; {policy["min_reviewers"]} required.')
    per_case_reviewers = {}
    for rating in submitted:
        if rating.choice != 'cannot_determine':
            per_case_reviewers.setdefault(rating.case_id, set()).add(rating.reviewer_id)
    covered = {case_id for case_id, ids in per_case_reviewers.items() if len(ids) >= max(1, policy['min_reviewers'])}
    check('Human case coverage', len(covered) >= policy['min_review_cases'], f'{len(covered)} cases have {max(1, policy["min_reviewers"])} decisive independent reviews; {policy["min_review_cases"]} required.')
    limitations = ['A seed does not guarantee generation reproducibility across hardware.', 'Similarity is not evidence of factual correctness or safety.', 'Uncertainty intervals are descriptive; no multiple-comparison adjustment is applied.']
    if count < 30:
        limitations.append('Small synthetic/smoke benchmark; not sufficient for production release decisions.')
    return {'verdict': 'PASS' if all(c['status'] == 'PASS' for c in checks) else 'FAIL', 'checks': checks, 'limitations': limitations, 'policy': policy}
