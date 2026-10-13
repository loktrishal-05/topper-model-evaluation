"""Start the free hosted API with durable storage and production-only accounts."""
import os
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url


def deployment_environment(values):
    env = dict(values)
    if env.get('DEMO_MODE', '').lower() != 'false':
        raise ValueError('Hosted deployment requires DEMO_MODE=false.')
    if env.get('COOKIE_SECURE', '').lower() != 'true':
        raise ValueError('Hosted deployment requires secure HTTPS cookies.')
    origin = urlsplit(env.get('FRONTEND_ORIGIN', ''))
    if origin.scheme != 'https' or not origin.hostname or origin.username or origin.password or origin.hostname in ('localhost', '127.0.0.1') or origin.path not in ('', '/') or origin.query or origin.fragment:
        raise ValueError('FRONTEND_ORIGIN must be the exact HTTPS frontend origin.')
    env['FRONTEND_ORIGIN'] = env['FRONTEND_ORIGIN'].rstrip('/')
    try:
        database = make_url(env.get('DATABASE_URL', ''))
    except Exception:
        raise ValueError('Set a valid dedicated PostgreSQL DATABASE_URL.') from None
    if database.drivername not in ('postgres', 'postgresql', 'postgresql+psycopg') or not database.host or not database.database:
        raise ValueError('Hosted deployment requires persistent PostgreSQL, not local SQLite.')
    if database.query.get('sslmode', 'require') not in ('require', 'verify-ca', 'verify-full'):
        raise ValueError('The hosted database connection must require TLS.')
    database = database.set(drivername='postgresql+psycopg').update_query_dict({'sslmode': database.query.get('sslmode', 'require')})
    env['DATABASE_URL'] = database.render_as_string(hide_password=False)
    if env.get('ARTIFACT_BACKEND') not in ('s3', 'database'):
        raise ValueError('Hosted artifacts require persistent database or private S3 storage; local files are ephemeral.')
    required = ('BOOTSTRAP_EMAIL',) + (('S3_BUCKET', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY') if env['ARTIFACT_BACKEND'] == 's3' else ())
    for key in required:
        if not env.get(key):
            raise ValueError(f'Set {key} privately in the hosting dashboard.')
    endpoint = env.get('S3_ENDPOINT_URL')
    if endpoint and (urlsplit(endpoint).scheme != 'https' or not urlsplit(endpoint).hostname):
        raise ValueError('S3_ENDPOINT_URL must use HTTPS.')
    if len(env.get('ARTIFACT_SIGNING_KEY', '').encode()) < 32:
        raise ValueError('Set a private ARTIFACT_SIGNING_KEY of at least 32 bytes.')
    password = env.get('BOOTSTRAP_PASSWORD', '')
    if len(password) < 12 or password in ('topper-demo-2026', 'topper-review-2026', 'replace-with-a-long-unique-password'):
        raise ValueError('Set a unique private bootstrap password of at least 12 characters.')
    if env.get('WORKER_BACKEND', 'local') != 'local' or env.get('ENABLE_ML_METRICS', 'false').lower() != 'false':
        raise ValueError('The free-service profile uses local CPU execution with optional ML disabled.')
    try:
        port = int(env.get('PORT', '10000'))
    except ValueError:
        raise ValueError('PORT must be a valid TCP port.') from None
    if not 1 <= port <= 65535:
        raise ValueError('PORT must be a valid TCP port.')
    return env, port


if __name__ == '__main__':
    environment, port = deployment_environment(os.environ)
    os.environ.update(environment)
    import uvicorn
    uvicorn.run('backend.main:app', host='0.0.0.0', port=port, workers=1)
