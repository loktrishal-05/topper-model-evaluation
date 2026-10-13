"""Consistent SQLite backup without stopping the development API."""
import argparse
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def backup_database(source: Path, destination: Path):
    if not source.is_file():
        raise ValueError(f'Database not found: {source}')
    if destination.exists():
        raise ValueError('Backup destination already exists; choose a new file to preserve prior backups.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f'file:{source.resolve().as_posix()}?mode=ro', uri=True) as live:
        with sqlite3.connect(destination) as saved:
            live.backup(saved)
            if saved.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('Backup failed the SQLite integrity check.')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('data/topper.db'))
    parser.add_argument('--output', type=Path, default=Path('backups') / f'topper-{datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")}.db')
    args = parser.parse_args()
    print(f'Backup verified: {backup_database(args.source, args.output)}')
    print('Backups contain user hashes and evaluation data. Store them privately. PostgreSQL deployments need pg_dump instead.')
