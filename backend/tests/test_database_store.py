import hashlib
import io
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.artifact_storage import DatabaseStore, verified_download
from backend.database import ArtifactObject
from backend.main import app
from backend.tests.test_api import login


def test_database_objects_survive_reconnect_and_refuse_overwrite(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "objects.db"}')
    ArtifactObject.__table__.create(engine)
    sessions = sessionmaker(engine)
    content = b'private evidence'
    metadata = {'size_bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
    key = 'a' * 64 + '/' + 'b' * 32
    store = DatabaseStore(sessions)
    store.put(key, io.BytesIO(content), metadata)
    engine.dispose()
    reconnected = DatabaseStore(sessions)
    assert reconnected.read(key).read() == content
    with pytest.raises(FileExistsError):
        reconnected.put(key, io.BytesIO(content), metadata)
    with pytest.raises(ValueError):
        reconnected.put(key, io.BytesIO(b'changed'), metadata)
    with pytest.raises(ValueError):
        reconnected.read('../escape')
    reconnected.check_ready()
    artifact = SimpleNamespace(storage_key=key, **metadata)
    with verified_download(reconnected, artifact) as download:
        assert download.read() == content
    reconnected.remove_failed_upload(key)
    with pytest.raises(FileNotFoundError):
        reconnected.read(key)


def test_database_artifact_api_preserves_private_download_permissions():
    with TestClient(app) as client:
        original = app.state.artifact_store
        app.state.artifact_store = DatabaseStore()
        try:
            login(client)
            assert client.get('/api/ready').status_code == 200
            response = client.post('/api/artifacts', data={'purpose': 'evidence'}, files={'file': ('evidence.txt', b'private database evidence', 'text/plain')})
            assert response.status_code == 200, response.text
            artifact = response.json()
            assert 'storage_key' not in artifact
            access = client.post(f'/api/artifacts/{artifact["id"]}/access').json()
            assert client.get(access['url']).content == b'private database evidence'
            assert client.get('/api/system').json()['dependencies'][1]['detail'] == 'database'
            login(client, reviewer=True)
            assert client.get(access['url']).status_code == 403
        finally:
            app.state.artifact_store = original
