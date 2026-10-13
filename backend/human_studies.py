import random
from collections import Counter, defaultdict
from types import SimpleNamespace
from uuid import uuid4
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from backend.database import Adjudication, Experiment, HumanStudy, Rating, RatingCorrection
from backend.evaluation import digest

RUBRIC = {'version': 'faithfulness-clarity-v1', 'faithfulness': 'Does the output preserve supported facts without adding unsupported claims?', 'clarity': 'Is the output clear, coherent, and easy to understand?', 'anchors': {'1': 'Major problems', '2': 'Several problems', '3': 'Acceptable with issues', '4': 'Minor issues', '5': 'No observed issues'}}


def create_study(db, experiment, budget=None, seed=42, rubric_version=None):
    db.execute(update(Experiment).where(Experiment.id == experiment.id).values(name=Experiment.name))
    existing = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
    if existing:
        if budget is not None:
            raise ValueError('The study is already frozen. Create a new experiment to change sampling or the rubric.')
        return existing
    cases = experiment.manifest['cases']
    if budget is not None and budget > len(cases):
        raise ValueError('Study budget exceeds the number of frozen cases.')
    budget = budget or len(cases)
    rubric = dict(RUBRIC)
    if experiment.manifest['dataset'].get('task') == 'text-to-image':
        rubric.update(version='image-alignment-quality-v1', faithfulness='Does the image follow the prompt and preserve its requested objects and relationships?', clarity='Is the image visually coherent and free of distracting artifacts?')
    if rubric_version and rubric_version != rubric['version']:
        raise ValueError('Select the versioned rubric for this dataset task.')
    strata = defaultdict(list)
    for case in cases:
        strata[tuple(sorted(case.get('tags', [])))].append(case['id'])
    if budget < len(strata):
        raise ValueError(f'Sample budget must cover all {len(strata)} tag-combination strata.')
    allocation = {key: 1 for key in strata}
    while sum(allocation.values()) < budget:
        available = [key for key in strata if allocation[key] < len(strata[key])]
        selected = max(sorted(available), key=lambda key: budget * len(strata[key]) / len(cases) - allocation[key])
        allocation[selected] += 1
    rng = random.Random(seed)
    selected = []
    description = []
    for key in sorted(strata):
        selected.extend(rng.sample(sorted(strata[key]), allocation[key]))
        description.append({'tags': list(key), 'population': len(strata[key]), 'sample': allocation[key], 'inclusion_probability': allocation[key] / len(strata[key])})
    selected.sort()
    sampling = {'method': 'stratified random by exact tag combination', 'seed': seed, 'population': len(cases), 'budget': budget, 'strata': description, 'estimate': 'Descriptive study statistics; no population preference inference.'}
    study = HumanStudy(id=str(uuid4()), experiment_id=experiment.id, rubric=rubric, sampling=sampling, case_ids=selected, checksum=digest({'rubric': rubric, 'sampling': sampling, 'case_ids': selected}))
    db.add(study)
    db.flush()
    return study


def effective_ratings(db, ratings):
    if not ratings:
        return []
    ids = [rating.id for rating in ratings]
    corrections = db.scalars(select(RatingCorrection).where(RatingCorrection.rating_id.in_(ids)).order_by(RatingCorrection.revision)).all()
    latest = {correction.rating_id: correction for correction in corrections}
    result = []
    for rating in ratings:
        row = {column.name: getattr(rating, column.name) for column in Rating.__table__.columns}
        correction = latest.get(rating.id)
        row['correction_revision'] = correction.revision if correction else 0
        if correction:
            row.update(choice=correction.choice, scores=correction.scores, note=correction.note)
        result.append(SimpleNamespace(**row))
    return result


def preference(rating):
    return rating.presentation[0 if rating.choice == 'A' else 1] if rating.choice in ['A', 'B'] else rating.choice


def disagreement_cases(ratings):
    groups = defaultdict(list)
    for rating in ratings:
        if rating.submitted:
            groups[rating.case_id].append(rating)
    result = []
    for case_id, group in groups.items():
        if len({r.reviewer_id for r in group}) < 2:
            continue
        votes = {preference(r) for r in group}
        consequential = {'baseline', 'candidate'}.issubset(votes)
        for side in ['baseline', 'candidate']:
            values = [r.scores[f'{"A" if r.presentation[0] == side else "B"}_faithfulness'] for r in group]
            consequential = consequential or max(values) - min(values) >= 2
        if not consequential:
            continue
        evidence = [{'id': r.id, 'reviewer': r.reviewer_id, 'choice': preference(r), 'scores': r.scores, 'revision': getattr(r, 'correction_revision', 0)} for r in sorted(group, key=lambda item: item.id)]
        # Keep the existing checksum contract while exposing the presentation mapping
        # needed to interpret each reviewer's A/B criterion scores correctly.
        aligned = [{**item, 'presentation': next(r.presentation for r in group if r.id == item['id'])} for item in evidence]
        result.append({'case_id': case_id, 'evidence_checksum': digest(evidence), 'reviewer_ids': [r.reviewer_id for r in group], 'evidence': aligned})
    return result


def adjudication_status(db, experiment_id, ratings):
    disagreements = disagreement_cases(ratings)
    approved = {(a.case_id, a.evidence_checksum) for a in db.scalars(select(Adjudication).where(Adjudication.experiment_id == experiment_id)) if a.choice != 'cannot_determine'}
    for item in disagreements:
        item['resolved'] = (item['case_id'], item['evidence_checksum']) in approved
    return disagreements


def weighted_agreement(ratings):
    values = {criterion: [] for criterion in ['faithfulness', 'clarity']}
    groups = defaultdict(list)
    for rating in ratings:
        if rating.submitted:
            groups[rating.case_id].append(rating)
    for group in groups.values():
        for i, first in enumerate(group):
            for second in group[i + 1:]:
                for side in ['baseline', 'candidate']:
                    a = 'A' if first.presentation[0] == side else 'B'
                    b = 'A' if second.presentation[0] == side else 'B'
                    for criterion in values:
                        values[criterion].append((first.scores[f'{a}_{criterion}'], second.scores[f'{b}_{criterion}']))
    result = {}
    for criterion, pairs in values.items():
        if not pairs:
            result[criterion] = None
            continue
        observed = sum((a - b) ** 2 for a, b in pairs) / (16 * len(pairs))
        left = Counter(a for a, _ in pairs)
        right = Counter(b for _, b in pairs)
        expected = sum((a - b) ** 2 * ca * cb for a, ca in left.items() for b, cb in right.items()) / (16 * len(pairs) ** 2)
        result[criterion] = 1 - observed / expected if expected > 0 else None
    return {'method': 'pooled pairwise quadratic-weighted kappa, aligned by canonical model', 'scores': result, 'limitation': 'Descriptive pooled statistic, not a study-design reliability certification; constant marginals are undefined.'}
