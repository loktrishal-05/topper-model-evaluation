from fastapi.testclient import TestClient
from sqlalchemy import select

from backend import main
from backend.database import Dataset, Session
from backend.demo import PUBLIC_DEMO_CREDENTIALS


def test_public_demo_is_usable_isolated_and_cannot_lock_out_visitors(monkeypatch):
    monkeypatch.setattr(main, 'PUBLIC_DEMO', True)
    with TestClient(main.app) as visitor:
        assert visitor.get('/api/health').json()['demo_credentials'] == PUBLIC_DEMO_CREDENTIALS
        response = visitor.post('/api/auth/login', json=PUBLIC_DEMO_CREDENTIALS)
        assert response.status_code == 200
        assert response.json()['public_demo'] is True
        workspace = visitor.get('/api/workspace').json()
        assert workspace['demo_mode'] is True
        assert workspace['datasets'] and workspace['models'] and workspace['experiments']
        assert all(item['project_id'] == 'public-demo' for item in workspace['datasets'])
        assert [item['id'] for item in visitor.get('/api/projects').json()['projects']] == ['public-demo']
        with Session() as db:
            private_dataset = db.scalar(select(Dataset).where(Dataset.project_id == 'default'))
            assert private_dataset
            private_id = private_dataset.id
        assert visitor.get('/api/datasets/' + private_id).status_code == 404
        assert visitor.post('/api/projects/default/select', json={}).status_code == 404
        for path, body in [
            ('/api/auth/password', {'current_password': PUBLIC_DEMO_CREDENTIALS['password'], 'new_password': 'changed-public-password'}),
            ('/api/auth/revoke-sessions', {}),
            ('/api/projects', {'name': 'Unbounded public project'}),
            ('/api/projects/memberships', {'email': 'demo@topper.local', 'role': 'owner'}),
            ('/api/members', {'email': 'public@example.test', 'name': 'Public', 'password': 'public-test-password', 'role': 'owner'}),
        ]:
            assert visitor.post(path, json=body).status_code == 403
        assert visitor.post('/api/models', json={'name': 'Public sample model', 'revision': 'sample-v1', 'config': {}}).status_code == 200
        assert visitor.get('/api/auth/me').json()['public_demo'] is True
        assert visitor.post('/api/auth/logout', json={}).status_code == 200
        assert visitor.post('/api/auth/login', json=PUBLIC_DEMO_CREDENTIALS).status_code == 200
    with TestClient(main.app) as restarted:
        assert restarted.post('/api/auth/login', json=PUBLIC_DEMO_CREDENTIALS).status_code == 200
        assert len(restarted.get('/api/workspace').json()['datasets']) == 1
    monkeypatch.setattr(main, 'PUBLIC_DEMO', False)
    with TestClient(main.app) as disabled:
        assert disabled.get('/api/health').json()['demo_credentials'] is None
        assert disabled.post('/api/auth/login', json=PUBLIC_DEMO_CREDENTIALS).status_code == 401
