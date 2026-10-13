import os
import tempfile
from pathlib import Path
import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix='topper-tests-'))
os.environ['DATABASE_URL'] = f'sqlite:///{(TEST_DIR / "test.db").as_posix()}'
os.environ['DEMO_MODE'] = 'true'
os.environ['ARTIFACT_ROOT'] = str(TEST_DIR / 'artifacts')
os.environ['ARTIFACT_BACKEND'] = 'local'
os.environ['ENABLE_DISPATCHER'] = 'false'
os.environ['JOB_LEASE_SECONDS'] = '3'
os.environ['ENABLE_ML_METRICS'] = 'false'
os.environ['ARTIFACT_SIGNING_KEY'] = 'test-only-artifact-signing-key-not-for-deployment'


@pytest.fixture(autouse=True)
def isolated_login_attempts():
    from backend.main import login_attempts
    from backend.database import LoginLimit, Session, engine
    from sqlalchemy import delete, inspect
    if inspect(engine).has_table('login_limits'):
        with Session() as db:
            db.execute(delete(LoginLimit))
            db.commit()
    login_attempts.clear()
    yield
    login_attempts.clear()
