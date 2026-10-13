from datetime import timedelta
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.database import Job, JobLease, Session
from backend.leases import LeaseLost, claim, fence, release, stamp
from backend.main import app
from backend.tests.test_api import login


def test_database_fences_duplicate_and_stale_worker():
    with TestClient(app) as client:
        login(client)
        experiment_id = client.get('/api/workspace').json()['experiments'][0]['id']
        with Session() as db:
            job = db.scalar(select(Job).where(Job.experiment_id == experiment_id))
            job_id = job.id
        first = claim(job_id)
        assert first is not None
        assert claim(job_id) is None
        with Session() as db:
            fence(db, job_id, first)
            db.commit()
            lease = db.get(JobLease, job_id)
            lease.expires_at = stamp() - timedelta(seconds=1)
            db.commit()
        second = claim(job_id)
        assert second is not None and second != first
        with Session() as db:
            with pytest.raises(LeaseLost):
                fence(db, job_id, first)
        release(job_id, first)
        with Session() as db:
            assert db.get(JobLease, job_id).owner_token == second
        release(job_id, second)
