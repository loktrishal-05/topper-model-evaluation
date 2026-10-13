from types import SimpleNamespace
import pytest
from backend.evaluation import dataset_health, decision, digest, evaluate
from backend.schemas import DatasetInput, ExperimentInput, GateInput


def cases():
    return [
        {'id': 'a', 'input': 'A source.', 'reference': 'The red fox jumps over the fence.', 'baseline': 'The red fox jumps over the fence.', 'candidate': 'The red fox jumps over the fence.', 'tags': ['safety']},
        {'id': 'b', 'input': 'Another source.', 'reference': 'The blue bird flies above the lake.', 'baseline': 'The blue bird flies above the lake.', 'candidate': 'The blue bird flies above the lake.', 'tags': ['safety']},
    ]


def test_identical_models_zero_paired_delta():
    result = evaluate(cases(), ['bleu', 'rouge1', 'rouge2', 'rougeL'], 42, lambda *args: None)
    assert result['metrics']['bleu']['baseline'] == pytest.approx(100)
    assert result['metrics']['rougeL']['baseline'] == pytest.approx(1)
    for metric in result['metrics'].values():
        assert metric['delta'] == 0
        assert metric['ci'] == [0, 0]
    assert 'version:2.5.1' in result['metrics']['bleu']['signature']


def test_missing_required_metric_cannot_pass():
    result = evaluate(cases(), ['rougeL', 'bertscore'], 42, lambda *args: None)
    policy = GateInput(min_cases=2, min_reviewers=0, min_review_cases=0).model_dump()
    experiment = SimpleNamespace(status='complete', manifest={'gates': policy, 'metrics': ['rougeL', 'bertscore']}, results=result)
    assert decision(experiment, [], [])['verdict'] == 'FAIL'
    assert result['metrics']['bertscore']['status'] == 'unsupported'
    assert 'candidate' not in result['metrics']['bertscore']


def test_critical_failure_veto_and_paired_review_coverage():
    result = evaluate(cases(), ['rougeL'], 42, lambda *args: None)
    policy = GateInput(min_cases=2, min_reviewers=2, min_review_cases=1).model_dump()
    experiment = SimpleNamespace(status='complete', manifest={'gates': policy, 'metrics': ['rougeL']}, results=result)
    ratings = [SimpleNamespace(submitted=True, reviewer_id='1', case_id='a', choice='A'), SimpleNamespace(submitted=True, reviewer_id='2', case_id='b', choice='B')]
    assert decision(experiment, ratings, [])['verdict'] == 'FAIL'
    ratings.append(SimpleNamespace(submitted=True, reviewer_id='2', case_id='a', choice='tie'))
    assert decision(experiment, ratings, [])['verdict'] == 'PASS'
    assert decision(experiment, ratings, [SimpleNamespace(severity='critical', resolved=False)])['verdict'] == 'FAIL'


def test_dataset_health_and_hash():
    rows = cases()
    rows[1]['input'] = rows[0]['input']
    assert dataset_health(rows)['duplicate_inputs'] == 1
    assert digest({'b': 2, 'a': 1}) == digest({'a': 1, 'b': 2})


def test_input_constraints():
    rows = cases()
    rows[1]['id'] = rows[0]['id']
    with pytest.raises(ValueError):
        DatasetInput(name='Bad benchmark', cases=rows)
    with pytest.raises(ValueError):
        ExperimentInput(name='Bad run', dataset_id='d', baseline_id='m', candidate_id='m')
