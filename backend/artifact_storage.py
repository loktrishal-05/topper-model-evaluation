"""Private local/S3 objects with server-generated keys and checked downloads."""
import hashlib
import io
import json
import os
import re
import tempfile
import warnings
from pathlib import Path

from PIL import Image, UnidentifiedImageError

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 16_000_000
KEY_PATTERN = re.compile(r'^[a-f0-9]{64}/[a-f0-9]{32}$')


def reject_nonfinite(value):
    raise ValueError(f'{value} is not a valid finite JSON number.')


def validate_upload(stream, filename):
    if not filename or len(filename) > 180 or filename in ['.', '..'] or any(ch in filename for ch in ['/', '\\']) or any(ord(ch) < 32 for ch in filename):
        raise ValueError('Use a plain filename without paths or control characters (up to 180 characters).')
    suffix = Path(filename).suffix.lower()
    image_types = {'.png': ('PNG', 'image/png'), '.jpg': ('JPEG', 'image/jpeg'), '.jpeg': ('JPEG', 'image/jpeg'), '.webp': ('WEBP', 'image/webp')}
    text_types = {'.json': 'application/json', '.jsonl': 'application/x-ndjson', '.csv': 'text/csv', '.txt': 'text/plain'}
    if suffix not in image_types and suffix not in text_types:
        raise ValueError('Supported artifacts: PNG, JPEG, WebP, JSON, JSONL, CSV, and UTF-8 TXT. Executable/HTML/SVG files are not accepted.')
    stream.seek(0)
    data = stream.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise ValueError('Artifact must contain 1 byte to 8 MB.')
    metadata = {}
    if suffix in image_types:
        expected, media_type = image_types[suffix]
        try:
            stream.seek(0)
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                with Image.open(stream) as image:
                    width, height = image.size
                    if image.format != expected or width * height > MAX_PIXELS or width <= 0 or height <= 0:
                        raise ValueError('Image format must match its extension and stay below 16 million pixels.')
                    metadata = {'width': width, 'height': height, 'format': image.format, 'mode': image.mode}
                    image.verify()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise ValueError('The image is invalid or exceeds safe decoding limits.') from exc
    else:
        media_type = text_types[suffix]
        try:
            text = data.decode('utf-8-sig')
            if suffix == '.json':
                json.loads(text, parse_constant=reject_nonfinite)
            if suffix == '.jsonl':
                for line in text.splitlines():
                    if line.strip():
                        json.loads(line, parse_constant=reject_nonfinite)
        except (UnicodeError, ValueError, RecursionError) as exc:
            raise ValueError('Text artifacts must be valid UTF-8; JSON/JSONL must be valid JSON.') from exc
        metadata = {'encoding': 'utf-8', 'lines': len(text.splitlines())}
    stream.seek(0)
    return {'media_type': media_type, 'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'metadata_json': metadata}


class LocalStore:
    kind = 'local'

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key):
        if not KEY_PATTERN.fullmatch(key):
            raise ValueError('Invalid private object key.')
        target = (self.root / key).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError('Private object path escaped the storage root.')
        return target

    def put(self, key, stream, metadata):
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive create: retry cannot overwrite a previously stored artifact.
        with target.open('xb') as saved:
            try:
                stream.seek(0)
                for chunk in iter(lambda: stream.read(65536), b''):
                    saved.write(chunk)
                saved.flush()
                os.fsync(saved.fileno())
            except Exception:
                saved.close()
                target.unlink(missing_ok=True)
                raise

    def read(self, key):
        return self.path(key).open('rb')

    def remove_failed_upload(self, key):
        self.path(key).unlink(missing_ok=True)


class S3Store:
    kind = 's3'

    def __init__(self, bucket=None, endpoint_url=None, access_key=None, secret_key=None):
        import boto3
        from botocore.config import Config
        self.bucket = bucket or os.getenv('S3_BUCKET')
        if not self.bucket:
            raise RuntimeError('S3_BUCKET is required for S3 artifact storage.')
        self.client = boto3.client('s3', endpoint_url=endpoint_url or os.getenv('S3_ENDPOINT_URL') or None, aws_access_key_id=access_key, aws_secret_access_key=secret_key, region_name=os.getenv('AWS_DEFAULT_REGION', 'us-east-1'), config=Config(signature_version='s3v4', connect_timeout=5, read_timeout=10, s3={'addressing_style': 'path'}, retries={'max_attempts': 3, 'mode': 'standard'}))

    def put(self, key, stream, metadata):
        if not KEY_PATTERN.fullmatch(key):
            raise ValueError('Invalid private object key.')
        stream.seek(0)
        self.client.put_object(Bucket=self.bucket, Key=key, Body=stream, ContentLength=metadata['size_bytes'], ContentType=metadata['media_type'], ContentDisposition='attachment', Metadata={'sha256': metadata['sha256']})

    def read(self, key):
        if not KEY_PATTERN.fullmatch(key):
            raise ValueError('Invalid private object key.')
        return self.client.get_object(Bucket=self.bucket, Key=key)['Body']

    def remove_failed_upload(self, key):
        self.client.delete_object(Bucket=self.bucket, Key=key)


class DatabaseStore:
    kind = 'database'

    def __init__(self, sessions=None):
        from backend.database import Session
        self.sessions = sessions or Session

    def validate_key(self, key):
        if not KEY_PATTERN.fullmatch(key):
            raise ValueError('Invalid private object key.')

    def put(self, key, stream, metadata):
        from sqlalchemy.exc import IntegrityError
        from backend.database import ArtifactObject
        self.validate_key(key)
        stream.seek(0)
        content = stream.read(MAX_BYTES + 1)
        if not content or len(content) > MAX_BYTES or len(content) != metadata['size_bytes'] or hashlib.sha256(content).hexdigest() != metadata['sha256']:
            raise ValueError('Artifact content does not match its validated size and checksum.')
        with self.sessions() as db:
            db.add(ArtifactObject(storage_key=key, content=content))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise FileExistsError('An existing artifact cannot be overwritten.') from None

    def read(self, key):
        from backend.database import ArtifactObject
        self.validate_key(key)
        with self.sessions() as db:
            saved = db.get(ArtifactObject, key)
            if saved is None:
                raise FileNotFoundError('Private artifact is unavailable.')
            return io.BytesIO(saved.content)

    def remove_failed_upload(self, key):
        from sqlalchemy import delete
        from backend.database import ArtifactObject
        self.validate_key(key)
        with self.sessions() as db:
            db.execute(delete(ArtifactObject).where(ArtifactObject.storage_key == key))
            db.commit()

    def check_ready(self):
        from sqlalchemy import select
        from backend.database import ArtifactObject
        with self.sessions() as db:
            db.execute(select(ArtifactObject.storage_key).limit(1))


def create_store():
    backend = os.getenv('ARTIFACT_BACKEND', 'local')
    if backend == 'local':
        return LocalStore(os.getenv('ARTIFACT_ROOT', 'data/artifacts'))
    if backend == 's3':
        return S3Store()
    if backend == 'database':
        return DatabaseStore()
    raise RuntimeError('ARTIFACT_BACKEND must be local, s3 or database.')


def verified_download(store, artifact):
    output = tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode='w+b')
    checksum = hashlib.sha256()
    count = 0
    try:
        source = store.read(artifact.storage_key)
        try:
            for chunk in iter(lambda: source.read(65536), b''):
                count += len(chunk)
                if count > artifact.size_bytes or count > MAX_BYTES:
                    raise ValueError('Artifact size changed after upload.')
                checksum.update(chunk)
                output.write(chunk)
        finally:
            source.close()
        if count != artifact.size_bytes or checksum.hexdigest() != artifact.sha256:
            raise ValueError('Artifact integrity check failed; refusing changed evidence.')
        output.seek(0)
        return output
    except Exception:
        output.close()
        raise
