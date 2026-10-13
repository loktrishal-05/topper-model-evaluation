"""Restore a verified local bundle into a new, self-contained directory."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.backup_bundle import create_bundle, verify_bundle


def restore_bundle(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError('Restore target already exists. Choose a NEW directory; nothing was overwritten.')
    if destination.is_relative_to(source):
        raise ValueError('Choose a restore target outside the backup bundle.')
    original = verify_bundle(source)
    restored = create_bundle(source / 'database.db', source / 'artifacts', destination)
    verify_bundle(destination)
    receipt = {'source_database_sha256': original['database_sha256'], 'restored_database_sha256': restored['database_sha256'], 'objects': len(restored['objects']), 'database_url': f'sqlite:///{(destination / "database.db").as_posix()}', 'artifact_root': str(destination / 'artifacts')}
    (destination / 'restore-receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = restore_bundle(args.bundle, args.destination)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f'Restore failed: {exc}\n')
    print(f'Verified restoration of the database and {receipt["objects"]} artifact objects.')
    print('Stop the API and workers before switching to these settings:')
    print(f'DATABASE_URL={receipt["database_url"]}')
    print(f'ARTIFACT_ROOT={receipt["artifact_root"]}')
    print('ARTIFACT_BACKEND=local')
