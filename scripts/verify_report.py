"""Verify downloaded TOPPER JSON evidence offline (integrity, not authenticity)."""
import argparse
import hashlib
import json
from pathlib import Path


def checksum(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def verify_report(report):
    snapshot = report.get('snapshot')
    if not isinstance(snapshot, dict) or not isinstance(report.get('checksum'), str):
        raise ValueError('Expected the complete JSON report export, including snapshot and checksum.')
    if checksum(snapshot) != report['checksum']:
        raise ValueError('Snapshot checksum mismatch: exported evidence has changed.')
    manifest = snapshot.get('manifest', {})
    declared = manifest.get('checksum')
    if checksum({key: value for key, value in manifest.items() if key != 'checksum'}) != declared:
        raise ValueError('Manifest checksum mismatch: the frozen contract has changed.')
    return {'report_id': report.get('id'), 'snapshot_checksum': report['checksum'], 'manifest_checksum': declared, 'decision': snapshot.get('decision', {}).get('verdict')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path, help='Downloaded JSON report from the Release reports screen')
    args = parser.parse_args()
    try:
        print(json.dumps(verify_report(json.loads(args.file.read_text(encoding='utf-8'))), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f'Verification failed: {exc}\n')
    print('Integrity verified. These hashes are not signatures and cannot prove authorship or model quality.')
