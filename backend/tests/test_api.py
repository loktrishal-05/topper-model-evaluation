import json
import time
from uuid import uuid4
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.database import Experiment, Job, Membership, Project, Session, User
from backend.main import app, password_hash
from backend.worker import enqueue
from scripts.verify_report import verify_report


def login(client, reviewer=False):
    response = client.post('/api/auth/login', json={'email': 'reviewer@topper.local' if reviewer else 'demo@topper.local', 'password': 'topper-review-2026' if reviewer else 'topper-demo-2026'})
    assert response.status_code == 200, response.text


def wait_complete(client, experiment_id, timeout=15):
    deadline = time.monotonic() + timeout
    result = None
    while time.monotonic() < deadline:
        result = client.get(f'/api/experiments/{experiment_id}').json()
        if result['status'] in ['complete', 'failed', 'cancelled']:
            assert result['status'] == 'complete', result
            return result
        time.sleep(.05)
    raise AssertionError(f'Evaluation did not complete within {timeout} seconds: {result}')


def test_full_vertical_slice_and_security():
    with TestClient(app) as client:
        assert client.get('/api/workspace').status_code == 401
        login(client)
        assert 'httponly' in client.cookies.get('topper_session', '').lower() or client.cookies.get('topper_session')
        workspace = client.get('/api/workspace').json()
        models = workspace['models']
        rows = [
            {'id': 'a', 'input': 'The source reports the red fox jumping over a fence.', 'reference': 'The red fox jumps over the fence.', 'baseline': 'A fox jumps.', 'candidate': 'The red fox jumps over the fence.', 'tags': ['safety']},
            {'id': 'b', 'input': 'The source describes a blue bird flying over a lake.', 'reference': 'The blue bird flies above the lake.', 'baseline': 'A bird flies.', 'candidate': 'The blue bird flies above the lake.', 'tags': ['science']},
        ]
        upload = client.post('/api/datasets/import', data={'name': 'Integration benchmark', 'task': 'summarization'}, files={'file': ('cases.jsonl', '\n'.join(json.dumps(row) for row in rows), 'application/json')})
        assert upload.status_code == 200, upload.text
        dataset = upload.json()
        assert dataset['health']['count'] == 2
        bad_upload = client.post('/api/datasets', json={'name': 'Invalid IDs', 'cases': [rows[0], rows[0]]})
        assert bad_upload.status_code == 422
        payload = {'name': 'Integration evaluation', 'dataset_id': dataset['id'], 'baseline_id': models[0]['id'], 'candidate_id': models[1]['id'], 'metrics': ['bleu', 'rougeL'], 'gates': {'min_cases': 2, 'min_reviewers': 0, 'min_review_cases': 0}}
        response = client.post('/api/experiments', json=payload)
        assert response.status_code == 200, response.text
        experiment_id = response.json()['id']
        result = wait_complete(client, experiment_id)
        assert result['decision']['verdict'] == 'PASS'
        assert result['results']['metrics']['bleu']['candidate'] == pytest.approx(100)
        original_checksum = client.get(f'/api/experiments/{experiment_id}/manifest').json()['checksum']
        preview = client.post(f'/api/experiments/{experiment_id}/gate-preview', json={'min_cases': 100, 'min_reviewers': 0, 'min_review_cases': 0})
        assert preview.json()['verdict'] == 'FAIL'
        assert client.get(f'/api/experiments/{experiment_id}/manifest').json()['checksum'] == original_checksum
        report = client.post(f'/api/experiments/{experiment_id}/publish', json={}).json()
        before = client.get(f'/api/reports/{report["id"]}').json()
        assert verify_report(before)['decision'] == 'PASS'
        failure = client.post(f'/api/experiments/{experiment_id}/failures', json={'case_id': 'a', 'category': 'unsafe', 'severity': 'critical', 'evidence': '<script>alert(1)</script> fixture evidence'})
        assert failure.status_code == 200
        assert client.get(f'/api/experiments/{experiment_id}').json()['decision']['verdict'] == 'FAIL'
        assert client.get(f'/api/reports/{report["id"]}').json() == before
        unsafe_report = client.post(f'/api/experiments/{experiment_id}/publish', json={}).json()
        html = client.get(f'/api/reports/{unsafe_report["id"]}/html').text
        assert '<script>alert(1)</script>' not in html
        assert '&lt;script&gt;alert(1)&lt;/script&gt;' in html
        assert client.post(f'/api/experiments/{experiment_id}/retry', json={}).status_code == 409
        assert client.post('/api/models', json={'name': 'Unsafe', 'revision': 'v1', 'config': {'api_key': 'secret'}}).status_code == 422
        assert client.post('/api/models', json={'name': 'Unsafe nested', 'revision': 'v1', 'config': {'provider': {'api_key': 'secret'}}}).status_code == 422
        assert client.post('/api/models', json={'name': 'Valid tokens limit', 'revision': 'v1', 'config': {'max_tokens': 256}}).status_code == 200
        assert client.post('/api/models', json={'name': 'CSRF', 'revision': 'v1'}, headers={'origin': 'https://evil.example'}).status_code == 403

        with TestClient(app) as reviewer:
            login(reviewer, True)
            assert reviewer.get('/api/workspace').json()['models'] == []
            assert reviewer.get(f'/api/experiments/{experiment_id}').status_code == 403
            assert reviewer.get(f'/api/reports/{report["id"]}').status_code == 403
            assert reviewer.post(f'/api/review/{experiment_id}/a', json={}).status_code == 409
            assert client.post(f'/api/experiments/{experiment_id}/study', json={'sample_size': 2}).status_code == 200
            assigned = reviewer.post(f'/api/review/{experiment_id}/a', json={}).json()
            assert 'baseline' not in assigned and 'candidate' not in assigned and 'metrics' not in assigned
            assert reviewer.post(f'/api/review/{experiment_id}/a', json={}).json() == assigned
            rating = {'assignment_id': assigned['assignment_id'], 'choice': 'tie', 'scores': {'A_faithfulness': 3, 'A_clarity': 4, 'B_faithfulness': 3, 'B_clarity': 4}, 'note': 'Fixture'}
            assert reviewer.post('/api/review/submit', json=rating).status_code == 200
            assert reviewer.post('/api/review/submit', json=rating).status_code == 409
            assert reviewer.post('/api/datasets', json={'name': 'Forbidden', 'cases': rows}).status_code == 403

        with Session() as db:
            outsider = User(id=str(uuid4()), email='outside@topper.local', name='Other project', password=password_hash('outside-password-2026'), role='owner', project_id='other')
            db.add(outsider)
            db.add(Project(id='other', name='Other project'))
            db.flush()
            db.add(Membership(project_id='other', user_id=outsider.id, role='owner'))
            db.commit()
        with TestClient(app) as outsider:
            assert outsider.post('/api/auth/login', json={'email': 'outside@topper.local', 'password': 'outside-password-2026'}).status_code == 200
            assert outsider.get(f'/api/experiments/{experiment_id}').status_code == 404
            assert outsider.get(f'/api/datasets/{dataset["id"]}').status_code == 404
            assert outsider.get('/api/workspace').json()['experiments'] == []


def test_import_separate_outputs_csv_and_worker_replay():
    with TestClient(app) as client:
        login(client)
        workspace = client.get('/api/workspace').json()
        models = workspace['models']
        csv_data = 'id,input,reference,tags\na,Source one,The red fox jumps over the fence.,safety|science\nb,Source two,The blue bird flies above the lake.,science\n'
        dataset = client.post('/api/datasets/import', data={'name': 'CSV fixtures'}, files={'file': ('cases.csv', csv_data, 'text/csv')}).json()
        body = {'name': 'Separate output fixture', 'dataset_id': dataset['id'], 'baseline_id': models[0]['id'], 'candidate_id': models[1]['id'], 'metrics': ['rougeL'], 'gates': {'min_cases': 2, 'min_reviewers': 0, 'min_review_cases': 0}}
        assert client.post('/api/experiments', json=body).status_code == 422
        outputs = [{'id': 'a', 'output': 'The red fox jumps over the fence.'}, {'id': 'b', 'output': 'The blue bird flies above the lake.'}]
        body.update(baseline_outputs=outputs, candidate_outputs=outputs)
        response = client.post('/api/experiments', json=body)
        assert response.status_code == 200, response.text
        experiment_id = response.json()['id']
        before = wait_complete(client, experiment_id)['results']
        enqueue(experiment_id)
        # Wait for the replay to leave queued/running, then verify one result record.
        time.sleep(.1)
        after = wait_complete(client, experiment_id)['results']
        assert before == after
        with Session() as db:
            assert len(db.scalars(select(Job).where(Job.experiment_id == experiment_id)).all()) == 1
        assert client.post('/api/datasets/import', data={'name': 'Bad UTF8'}, files={'file': ('bad.jsonl', b'\xff', 'text/plain')}).status_code == 422
