import io
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from backend.artifact_storage import S3Store, validate_upload, verified_download
from backend.tests.test_artifacts import image_bytes


@pytest.mark.skipif(not os.getenv('TEST_S3_ENDPOINT_URL'), reason='Set TEST_S3_ENDPOINT_URL and test credentials for a real private S3/MinIO integration.')
def test_real_minio_upload_stream_checksum_and_tamper_detection():
    store = S3Store(bucket=f'topper-test-{uuid4().hex}', endpoint_url=os.environ['TEST_S3_ENDPOINT_URL'], access_key=os.environ['TEST_S3_ACCESS_KEY'], secret_key=os.environ['TEST_S3_SECRET_KEY'])
    store.client.create_bucket(Bucket=store.bucket)
    key = f'{"a" * 64}/{uuid4().hex}'
    try:
        payload = image_bytes()
        metadata = validate_upload(io.BytesIO(payload), 'fixture.png')
        store.put(key, io.BytesIO(payload), metadata)
        remote = store.client.head_object(Bucket=store.bucket, Key=key)
        assert remote['Metadata']['sha256'] == metadata['sha256']
        assert remote['ContentType'] == 'image/png'
        artifact = SimpleNamespace(storage_key=key, **metadata)
        with verified_download(store, artifact) as result:
            assert result.read() == payload
        store.client.put_object(Bucket=store.bucket, Key=key, Body=b'changed remote evidence')
        with pytest.raises(ValueError, match='integrity|size changed'):
            verified_download(store, artifact)
    finally:
        store.remove_failed_upload(key)
        store.client.delete_bucket(Bucket=store.bucket)
