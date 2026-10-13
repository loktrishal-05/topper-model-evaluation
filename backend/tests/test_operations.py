from fastapi.testclient import TestClient
from backend.main import app
from backend.tests.test_api import login


def test_runtime_diagnostics_are_owner_only_and_project_scoped():
    with TestClient(app) as client:
        assert client.get('/api/system').status_code == 401
        login(client)
        result = client.get('/api/system')
        assert result.status_code == 200
        body = result.json()
        ids = {item['id'] for item in client.get('/api/workspace').json()['experiments']}
        assert all(job['experiment_id'] in ids for job in body['jobs'])
        assert all('owner_token' not in job for job in body['jobs'])
        assert body['dependencies'][0]['status'] == 'ready'
        login(client, reviewer=True)
        assert client.get('/api/system').status_code == 403
