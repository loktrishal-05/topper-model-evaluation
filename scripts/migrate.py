import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
from backend.database import engine
from backend.schema import HEAD, upgrade_database

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Upgrade TOPPER without deleting existing evaluation evidence.')
    parser.add_argument('--adopt-legacy', action='store_true', help='Validate and adopt the original unversioned schema. Make a backup first.')
    args = parser.parse_args()
    upgrade_database(engine, allow_legacy_adoption=args.adopt_legacy)
    print(f'Database is at revision {HEAD}. Existing report snapshots are unchanged.')
