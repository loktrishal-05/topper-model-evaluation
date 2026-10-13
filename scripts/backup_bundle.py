"""Consistent SQLite snapshot plus every referenced local artifact, with verification."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
from scripts.backup import backup_database

KEY_PATTERN = re.compile(r'^[a-f0-9]{64}/[a-f0-9]{32}$')


def sha256_file(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(65536), b''):
            result.update(chunk)
    return result.hexdigest()


def checked_object_path(root, key):
    if not KEY_PATTERN.fullmatch(key):
        raise ValueError('Backup contains an invalid artifact key.')
    path = (root / key).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Artifact path escaped the backup/storage root.')
    return path


def referenced_objects(database):
    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'artifacts' not in tables:
            return []
        return [dict(row) for row in connection.execute('SELECT storage_key,sha256,size_bytes,metadata_json FROM artifacts')]


def create_bundle(database, artifact_root, destination):
    if destination.exists():
        raise ValueError('Backup directory already exists; refusing to overwrite it.')
    destination.mkdir(parents=True)
    saved_database = backup_database(database, destination / 'database.db')
    objects = []
    for artifact in referenced_objects(saved_database):
        metadata = json.loads(artifact['metadata_json'])
        if metadata.get('storage_backend') != 'local':
            raise ValueError('This database contains non-local objects. Back up that private S3 store separately; no complete local bundle was created.')
        source = checked_object_path(artifact_root, artifact['storage_key'])
        target = checked_object_path(destination / 'artifacts', artifact['storage_key'])
        target.parent.mkdir(parents=True, exist_ok=True)
        checksum = hashlib.sha256()
        count = 0
        with source.open('rb') as original, target.open('xb') as saved:
            for chunk in iter(lambda: original.read(65536), b''):
                count += len(chunk)
                if count > artifact['size_bytes']:
                    raise ValueError('Artifact changed during backup; bundle is incomplete.')
                checksum.update(chunk)
                saved.write(chunk)
        if count != artifact['size_bytes'] or checksum.hexdigest() != artifact['sha256']:
            raise ValueError('Artifact checksum changed; bundle is incomplete.')
        objects.append({'key': artifact['storage_key'], 'sha256': artifact['sha256'], 'size_bytes': count})
    manifest = {'version': 1, 'created_at': datetime.now(timezone.utc).isoformat(), 'database_sha256': sha256_file(saved_database), 'objects': objects, 'scope': 'SQLite database and referenced local objects only; secrets/signing tickets are excluded'}
    verify_bundle(destination, manifest=manifest)
    # The manifest is written only after verification and serves as the completion marker.
    (destination / 'bundle.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


def verify_bundle(directory, manifest=None):
    manifest = manifest or json.loads((directory / 'bundle.json').read_text(encoding='utf-8'))
    database = directory / 'database.db'
    if sha256_file(database) != manifest['database_sha256']:
        raise ValueError('Backup database checksum mismatch.')
    with sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro', uri=True) as connection:
        if connection.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Backup database integrity check failed.')
    records = referenced_objects(database)
    expected = {item['key']: item for item in manifest['objects']}
    if len(expected) != len(manifest['objects']) or set(expected) != {item['storage_key'] for item in records}:
        raise ValueError('Backup object inventory does not match the database.')
    for record in records:
        item = expected[record['storage_key']]
        path = checked_object_path(directory / 'artifacts', record['storage_key'])
        if item['sha256'] != record['sha256'] or item['size_bytes'] != record['size_bytes'] or path.stat().st_size != record['size_bytes'] or sha256_file(path) != record['sha256']:
            raise ValueError('Backup artifact checksum/size mismatch.')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Override the SQLite file configured by DATABASE_URL')
    parser.add_argument('--artifact-root', type=Path, default=Path(os.getenv('ARTIFACT_ROOT', 'data/artifacts')))
    parser.add_argument('--output', type=Path, default=Path('backups') / f'bundle-{datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")}-{uuid4().hex[:8]}')
    parser.add_argument('--verify', type=Path, help='Verify an existing bundle without changing it')
    args = parser.parse_args()
    try:
        if not args.verify and args.source is None:
            url = make_url(os.getenv('DATABASE_URL', 'sqlite:///./data/topper.db'))
            if not url.drivername.startswith('sqlite') or not url.database or url.database == ':memory:':
                raise ValueError('Local bundles require file-backed SQLite. Use pg_dump and provider-object backups for PostgreSQL/S3 deployments.')
            args.source = Path(url.database)
        result = verify_bundle(args.verify) if args.verify else create_bundle(args.source, args.artifact_root, args.output)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f'Backup verification failed: {exc}\n')
    print(f'Verified {len(result["objects"])} referenced artifacts and a consistent database snapshot.')
    if not args.verify:
        print(f'Backup directory: {args.output}')
    print('Store privately. Restore into NEW database/object locations; configure matching paths. Hashes are integrity checks, not signatures.')
