import hashlib
import io
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select

from backend.artifact_signing import issue, verify
from backend.artifact_storage import LocalStore, validate_upload, verified_download
from backend.database import Artifact, Session
from backend.main import app
from backend.tests.test_api import login


def image_bytes():
    data = io.BytesIO()
    Image.new('RGB', (8, 6), '#17614b').save(data, format='PNG')
    return data.getvalue()


def test_upload_validation_and_private_keys(tmp_path):
    payload = image_bytes()
    metadata = validate_upload(io.BytesIO(payload), 'fixture.png')
    assert metadata['metadata_json']['width'] == 8
    assert metadata['metadata_json']['height'] == 6
    assert metadata['sha256'] == hashlib.sha256(payload).hexdigest()
    for filename, data in [('../escape.png', payload), ('evil.svg', b'<svg/>'), ('fake.png', b'not an image'), ('wrong.jpg', payload), ('invalid.json', b'{'), ('nonfinite.json', b'{"score":NaN}')]:
        with pytest.raises(ValueError):
            validate_upload(io.BytesIO(data), filename)
    store = LocalStore(tmp_path)
    with pytest.raises(ValueError):
        store.path('../outside')


def test_signed_ticket_is_bound_and_expires():
    artifact = SimpleNamespace(id='a', project_id='project', sha256='checksum')
    token, expiry = issue(b'k' * 32, artifact, 'owner', timestamp=100)
    assert verify(b'k' * 32, token, artifact, 'owner', timestamp=101)['expires'] == expiry
    for user, timestamp, altered in [('other', 101, token), ('owner', expiry, token), ('owner', 101, token + 'altered')]:
        with pytest.raises(ValueError):
            verify(b'k' * 32, altered, artifact, user, timestamp=timestamp)


def test_artifact_api_integrity_and_reviewer_permissions():
    with TestClient(app) as client:
        login(client)
        experiment_id = client.get('/api/workspace').json()['experiments'][0]['id']
        payload = image_bytes()
        response = client.post('/api/artifacts', data={'experiment_id': experiment_id, 'purpose': 'reference-image'}, files={'file': ('evidence.png', payload, 'application/octet-stream')})
        assert response.status_code == 200, response.text
        artifact = response.json()
        assert artifact['media_type'] == 'image/png'
        assert 'storage_key' not in artifact
        access = client.post(f'/api/artifacts/{artifact["id"]}/access', json={}).json()
        download = client.get(access['url'])
        assert download.status_code == 200
        assert download.content == payload
        assert download.headers['x-artifact-sha256'] == hashlib.sha256(payload).hexdigest()
        assert 'attachment' in download.headers['content-disposition']
        assert client.get(f'/api/artifacts/{artifact["id"]}/download').status_code == 403
        with TestClient(app) as reviewer:
            login(reviewer, True)
            assert reviewer.get(access['url']).status_code == 403
            assert reviewer.post('/api/artifacts', files={'file': ('reviewer.txt', b'content')}).status_code == 403
        with Session() as db:
            stored = db.get(Artifact, artifact['id'])
            path = app.state.artifact_store.path(stored.storage_key)
            path.write_bytes(b'changed evidence')
        assert client.get(access['url']).status_code == 409
        assert client.post('/api/artifacts', files={'file': ('../escape.txt', b'fixture')}).status_code == 422


def test_chunked_body_limit_without_content_length():
    with TestClient(app) as client:
        login(client)
        def chunks():
            yield b'{"name":"'
            for _ in range(13):
                yield b'x' * (1024 * 1024)
            yield b'","revision":"v1"}'
        response = client.post('/api/models', content=chunks(), headers={'content-type': 'application/json'})
        assert response.status_code == 413, response.text
