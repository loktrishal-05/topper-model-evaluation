from copy import deepcopy
import pytest
from scripts.verify_report import checksum, verify_report


def test_offline_report_integrity_and_tamper_detection():
    manifest = {'schema_version': 1, 'seed': 42, 'cases': [{'id': '1', 'input': 'Café'}]}
    manifest['checksum'] = checksum(manifest)
    snapshot = {'manifest': manifest, 'decision': {'verdict': 'FAIL'}}
    report = {'id': 'fixture', 'snapshot': snapshot, 'checksum': checksum(snapshot)}
    assert verify_report(report)['decision'] == 'FAIL'
    altered = deepcopy(report)
    altered['snapshot']['decision']['verdict'] = 'PASS'
    with pytest.raises(ValueError, match='Snapshot checksum mismatch'):
        verify_report(altered)
    altered['snapshot']['manifest']['seed'] = 43
    altered['checksum'] = checksum(altered['snapshot'])
    with pytest.raises(ValueError, match='Manifest checksum mismatch'):
        verify_report(altered)
