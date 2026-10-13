import pytest
from sqlalchemy.engine import make_url

from backend.deploy import deployment_environment


def settings():
    return {
        'DEMO_MODE': 'false', 'COOKIE_SECURE': 'true',
        'FRONTEND_ORIGIN': 'https://topper-model-evaluation.netlify.app/',
        'DATABASE_URL': 'postgresql://test-owner:test-only-password@db.example.test/topper',
        'ARTIFACT_BACKEND': 's3', 'S3_BUCKET': 'private-test-fixture',
        'S3_ENDPOINT_URL': 'https://storage.example.test',
        'AWS_ACCESS_KEY_ID': 'test-only-access', 'AWS_SECRET_ACCESS_KEY': 'test-only-secret',
        'ARTIFACT_SIGNING_KEY': 'test-only-signing-key-not-for-deployment',
        'BOOTSTRAP_EMAIL': 'owner@example.test', 'BOOTSTRAP_PASSWORD': 'test-only-owner-password',
    }


def test_hosted_configuration_normalizes_postgres_without_mutating_input():
    original = settings()
    configured, port = deployment_environment(original)
    url = make_url(configured['DATABASE_URL'])
    assert url.drivername == 'postgresql+psycopg'
    assert url.password == 'test-only-password'
    assert url.query['sslmode'] == 'require'
    assert configured['FRONTEND_ORIGIN'] == 'https://topper-model-evaluation.netlify.app'
    assert port == 10000
    assert original['DATABASE_URL'].startswith('postgresql://')


def test_hosted_database_artifacts_do_not_need_s3_credentials():
    env = settings()
    env['ARTIFACT_BACKEND'] = 'database'
    for key in ('S3_BUCKET', 'S3_ENDPOINT_URL', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY'):
        env.pop(key)
    configured, _ = deployment_environment(env)
    assert configured['ARTIFACT_BACKEND'] == 'database'


@pytest.mark.parametrize('key,value', [
    ('DEMO_MODE', 'true'), ('COOKIE_SECURE', 'false'),
    ('FRONTEND_ORIGIN', 'http://localhost:3000'),
    ('FRONTEND_ORIGIN', 'https://example.test/workbench'),
    ('DATABASE_URL', 'sqlite:///data/topper.db'),
    ('DATABASE_URL', 'postgresql://test:test@db.example.test/topper?sslmode=disable'),
    ('ARTIFACT_BACKEND', 'local'), ('S3_BUCKET', ''),
    ('AWS_SECRET_ACCESS_KEY', ''), ('S3_ENDPOINT_URL', 'http://storage.example.test'),
    ('ARTIFACT_SIGNING_KEY', 'short'), ('BOOTSTRAP_PASSWORD', 'topper-demo-2026'),
    ('WORKER_BACKEND', 'celery'), ('ENABLE_ML_METRICS', 'true'), ('PORT', '0'),
])
def test_hosted_configuration_refuses_incomplete_or_ephemeral_setup(key, value):
    env = settings()
    env[key] = value
    with pytest.raises(ValueError) as error:
        deployment_environment(env)
    assert 'test-only-password' not in str(error.value)
    assert 'test-only-secret' not in str(error.value)
