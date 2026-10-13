"""Synthetic infrastructure judgments; these do not measure human model quality."""
from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.database import Rating, Report, Session
from backend.main import app
from backend.tests.test_api import login, wait_complete


def experiment(client, **gates):
    workspace = client.get('/api/workspace').json()
    cases = [{'id': name, 'input': 'Synthetic source ' + name, 'reference': 'The red fox runs.', 'baseline': 'The red fox runs.', 'candidate': 'The red fox runs.', 'tags': ['fixture']} for name in ['first', 'second']]
    dataset = client.post('/api/datasets', json={'name': 'Synthetic governance fixture', 'synthetic': True, 'cases': cases}).json()
    response = client.post('/api/experiments', json={'name': 'Synthetic governance fixture', 'dataset_id': dataset['id'], 'baseline_id': workspace['models'][0]['id'], 'candidate_id': workspace['models'][1]['id'], 'metrics': ['rougeL'], 'gates': {'min_cases': 2, 'min_reviewers': 0, 'min_review_cases': 0, **gates}})
    assert response.status_code == 200, response.text
    return wait_complete(client, response.json()['id'])


def test_corrections_adjudication_snapshot_and_nonwaivable_evidence():
    with TestClient(app) as owner:
        login(owner)
        item = experiment(owner, min_delta=.1, min_reviewers=2, min_review_cases=1)
        eid = item['id']
        assert owner.get('/api/review/inbox').status_code == 200
        assert owner.get(f'/api/experiments/{eid}').json()['study'] is None
        assert owner.post(f'/api/experiments/{eid}/study', json={'sample_size': 2, 'rubric_version': 'faithfulness-clarity-v1'}).status_code == 200
        assert owner.post(f'/api/experiments/{eid}/study', json={'sample_size': 2}).status_code == 422
        assignments = []
        for index in range(2):
            email = f'{uuid4().hex}@fixture.local'
            assert owner.post('/api/members', json={'name': 'Synthetic reviewer', 'email': email, 'password': 'synthetic-test-password'}).status_code == 200
            reviewer = TestClient(app)
            assert reviewer.post('/api/auth/login', json={'email': email, 'password': 'synthetic-test-password'}).status_code == 200
            task = reviewer.post(f'/api/review/{eid}/first', json={}).json()
            with Session() as db:
                presentation = db.get(Rating, task['assignment_id']).presentation
            side = 'baseline' if index == 0 else 'candidate'
            choice = 'A' if presentation[0] == side else 'B'
            scores = {f'{letter}_{criterion}': 3 for letter in ['A', 'B'] for criterion in ['faithfulness', 'clarity']}
            assert reviewer.post('/api/review/submit', json={'assignment_id': task['assignment_id'], 'choice': choice, 'scores': scores, 'note': 'Synthetic automated judgment'}).status_code == 200
            assignments.append((reviewer, task, choice, scores))
        current = owner.get(f'/api/experiments/{eid}/adjudication').json()['cases'][0]
        assert current['resolved'] is False
        adjudication = {'case_id': 'first', 'evidence_checksum': current['evidence_checksum'], 'choice': 'tie', 'reason': 'Synthetic infrastructure adjudication only'}
        assert owner.post(f'/api/experiments/{eid}/adjudication', json=adjudication).status_code == 200
        assert owner.post(f'/api/experiments/{eid}/exceptions', json={'check_name': 'Practical improvement', 'reason': 'Synthetic exception for test coverage only'}).status_code == 200
        assert owner.get(f'/api/experiments/{eid}').json()['decision']['verdict'] == 'CONDITIONAL PASS'
        report = owner.post(f'/api/experiments/{eid}/publish', json={}).json()
        before = owner.get(f'/api/reports/{report["id"]}').json()
        reviewer, task, choice, scores = assignments[0]
        correction = {'rating_id': task['assignment_id'], 'expected_revision': 0, 'choice': choice, 'scores': scores, 'reason': 'Synthetic correction changes evidence revision'}
        assert reviewer.post('/api/review/corrections', json=correction).status_code == 200
        assert reviewer.post('/api/review/corrections', json=correction).status_code == 409
        assert owner.get(f'/api/experiments/{eid}').json()['decision']['verdict'] == 'FAIL'
        assert owner.post(f'/api/experiments/{eid}/adjudication', json=adjudication).status_code == 409
        assert owner.get(f'/api/reports/{report["id"]}').json() == before
        for check in ['Execution complete', 'ROUGE-L evidence', 'Critical failure veto', 'Human case coverage', 'Consequential human disagreements', 'Required uncertainty evidence']:
            assert owner.post(f'/api/experiments/{eid}/exceptions', json={'check_name': check, 'reason': 'A prohibited waiver must be rejected'}).status_code == 422
        html = owner.get(f'/api/reports/{report["id"]}/html').text
        assert 'Independent adjudication' in html and 'Approved policy exceptions' in html
        pdf = owner.get(f'/api/reports/{report["id"]}/pdf')
        assert pdf.status_code == 200, pdf.text[:300] if pdf.status_code != 200 else ''
        assert pdf.content.startswith(b'%PDF')
        for reviewer, *_ in assignments:
            reviewer.close()


def test_projects_membership_revocation_and_password_sessions():
    with TestClient(app) as owner:
        login(owner)
        original = owner.get('/api/auth/me').json()
        first_dataset = owner.get('/api/workspace').json()['datasets'][0]['id']
        project = owner.post('/api/projects', json={'name': 'Isolated fixture project'}).json()
        assert owner.post(f'/api/projects/{project["id"]}/select', json={}).status_code == 200
        assert owner.get(f'/api/datasets/{first_dataset}').status_code == 404
        assert owner.get('/api/workspace').json()['datasets'] == []
        assert owner.post('/api/projects/memberships', json={'email': original['email'], 'role': 'reviewer'}).status_code == 409
        email = f'{uuid4().hex}@fixture.local'
        member = owner.post('/api/members', json={'name': 'Disposable synthetic member', 'email': email, 'password': 'synthetic-member-password'}).json()
        reviewer = TestClient(app)
        assert reviewer.post('/api/auth/login', json={'email': email, 'password': 'synthetic-member-password'}).status_code == 200
        assert reviewer.post('/api/projects', json={'name': 'Forbidden project'}).status_code == 403
        assert reviewer.post(f'/api/projects/{original["project_id"]}/select', json={}).status_code == 404
        assert reviewer.post('/api/auth/password', json={'current_password': 'synthetic-member-password', 'new_password': 'synthetic-new-password'}).status_code == 200
        assert reviewer.get('/api/auth/me').status_code == 401
        assert reviewer.post('/api/auth/login', json={'email': email, 'password': 'synthetic-new-password'}).status_code == 200
        assert owner.post(f'/api/members/{member["id"]}/revoke', json={}).status_code == 200
        assert reviewer.get('/api/review/mine').status_code in [401, 403]
        reviewer.close()
