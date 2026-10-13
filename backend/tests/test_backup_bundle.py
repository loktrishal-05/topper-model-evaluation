import hashlib
import json
import sqlite3

import pytest
from scripts.backup_bundle import create_bundle, verify_bundle
from scripts.restore_bundle import restore_bundle


def test_local_bundle_restores_database_and_referenced_objects(tmp_path):
    source = tmp_path / 'database.db'
    root = tmp_path / 'objects'
    key = f'{"a" * 64}/{"b" * 32}'
    payload = b'original fixture evidence'
    object_path = root / key
    object_path.parent.mkdir(parents=True)
    object_path.write_bytes(payload)
    with sqlite3.connect(source) as db:
        db.execute('CREATE TABLE artifacts (storage_key TEXT, sha256 TEXT, size_bytes INTEGER, metadata_json TEXT)')
        db.execute('INSERT INTO artifacts VALUES (?,?,?,?)', (key, hashlib.sha256(payload).hexdigest(), len(payload), json.dumps({'storage_backend': 'local'})))
    destination = tmp_path / 'new-backup'
    result = create_bundle(source, root, destination)
    assert len(result['objects']) == 1
    assert (destination / 'artifacts' / key).read_bytes() == payload
    assert verify_bundle(destination) == result
    restored = tmp_path / 'restored-workspace'
    receipt = restore_bundle(destination, restored)
    assert receipt['objects'] == 1
    assert (restored / 'artifacts' / key).read_bytes() == payload
    with sqlite3.connect(restored / 'database.db') as db:
        assert db.execute('SELECT sha256 FROM artifacts').fetchone()[0] == hashlib.sha256(payload).hexdigest()
    with pytest.raises(ValueError, match='already exists'):
        restore_bundle(destination, restored)
    (destination / 'artifacts' / key).write_bytes(b'changed backup')
    with pytest.raises(ValueError, match='checksum/size mismatch'):
        verify_bundle(destination)
    with pytest.raises(ValueError, match='checksum/size mismatch'):
        restore_bundle(destination, tmp_path / 'tampered-restore')
    assert not (tmp_path / 'tampered-restore').exists()


def test_incomplete_bundle_is_not_marked_complete(tmp_path):
    source = tmp_path / 'database.db'
    with sqlite3.connect(source) as db:
        db.execute('CREATE TABLE artifacts (storage_key TEXT, sha256 TEXT, size_bytes INTEGER, metadata_json TEXT)')
        db.execute('INSERT INTO artifacts VALUES (?,?,?,?)', ('../escape', 'checksum', 3, json.dumps({'storage_backend': 'local'})))
    destination = tmp_path / 'incomplete'
    with pytest.raises(ValueError, match='invalid artifact key'):
        create_bundle(source, tmp_path / 'objects', destination)
    assert not (destination / 'bundle.json').exists()
