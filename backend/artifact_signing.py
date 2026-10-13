"""Short-lived HMAC tickets bound to one account, project, and artifact checksum."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path


def load_key(demo):
    configured = os.getenv('ARTIFACT_SIGNING_KEY')
    if configured:
        if len(configured.encode()) < 32:
            raise RuntimeError('ARTIFACT_SIGNING_KEY must contain at least 32 bytes.')
        return configured.encode()
    if not demo:
        raise RuntimeError('Set a unique ARTIFACT_SIGNING_KEY before starting a non-demo API.')
    path = Path('data/artifact-signing.key')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'wb') as key_file:
            key_file.write(secrets.token_bytes(48))
    except FileExistsError:
        pass
    key = path.read_bytes()
    if len(key) < 32:
        raise RuntimeError('Local signing key is incomplete. Check data/artifact-signing.key.')
    return key


def encode(data):
    return base64.urlsafe_b64encode(data).decode().rstrip('=')


def issue(key, artifact, user_id, ttl=120, timestamp=None):
    expires = (int(time.time()) if timestamp is None else timestamp) + ttl
    payload = {'artifact': artifact.id, 'project': artifact.project_id, 'user': user_id, 'sha256': artifact.sha256, 'expires': expires}
    body = encode(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode())
    return f'{body}.{encode(hmac.new(key, body.encode(), hashlib.sha256).digest())}', expires


def verify(key, token, artifact, user_id, timestamp=None):
    if not token or len(token) > 2000:
        raise ValueError('Download ticket is missing or malformed.')
    try:
        body, signature = token.split('.')
        expected = encode(hmac.new(key, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError('Download ticket signature is invalid.')
        payload = json.loads(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)))
        stamp = int(time.time()) if timestamp is None else timestamp
        if payload['expires'] <= stamp or payload['expires'] > stamp + 120:
            raise ValueError('Download ticket expired. Request a new link.')
        if (payload['artifact'], payload['project'], payload['user'], payload['sha256']) != (artifact.id, artifact.project_id, user_id, artifact.sha256):
            raise ValueError('Download ticket does not authorize this artifact/account.')
    except (KeyError, TypeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError('Download ticket is malformed.') from exc
    return payload
