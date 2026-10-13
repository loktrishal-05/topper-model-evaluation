import os
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from backend.database import Job, JobLease, ResourceLease, Session


def stamp():
    return datetime.now(timezone.utc)


def duration():
    return max(3, int(os.getenv('JOB_LEASE_SECONDS', '180')))


class LeaseLost(Exception):
    pass


def ensure(db, job_id):
    if not db.get(JobLease, job_id):
        try:
            with db.begin_nested():
                db.add(JobLease(job_id=job_id))
                db.flush()
        except IntegrityError:
            pass


def claim(job_id, resource=None):
    token = secrets.token_hex(24)
    with Session() as db:
        try:
            ensure(db, job_id)
            db.commit()
        except IntegrityError:
            db.rollback()
        current = stamp()
        acquired = db.execute(update(JobLease).execution_options(synchronize_session=False).where(JobLease.job_id == job_id, or_(JobLease.owner_token.is_(None), JobLease.expires_at <= current)).values(owner_token=token, expires_at=current + timedelta(seconds=duration()), resource_name=resource))
        if acquired.rowcount != 1:
            db.rollback()
            return None
        if resource:
            try:
                with db.begin_nested():
                    if not db.get(ResourceLease, resource):
                        db.add(ResourceLease(name=resource))
                        db.flush()
            except IntegrityError:
                pass
            capacity = db.execute(update(ResourceLease).execution_options(synchronize_session=False).where(ResourceLease.name == resource, or_(ResourceLease.owner_token.is_(None), ResourceLease.expires_at <= current)).values(owner_token=token, expires_at=current + timedelta(seconds=duration())))
            if capacity.rowcount != 1:
                db.rollback()
                return None
        db.commit()
        return token if acquired.rowcount == 1 else None


def fence(db, job_id, token):
    current = stamp()
    # This conditional write obtains a database row/write lock BEFORE evidence writes.
    owned = db.execute(update(JobLease).execution_options(synchronize_session=False).where(JobLease.job_id == job_id, JobLease.owner_token == token, JobLease.expires_at > current).values(owner_token=token))
    if owned.rowcount != 1:
        raise LeaseLost('Worker lease expired or was superseded; stale writes are prohibited.')
    resource_name = db.get(JobLease, job_id).resource_name
    if resource_name:
        owned = db.execute(update(ResourceLease).execution_options(synchronize_session=False).where(ResourceLease.name == resource_name, ResourceLease.owner_token == token, ResourceLease.expires_at > current).values(owner_token=token))
        if owned.rowcount != 1:
            raise LeaseLost('Heavy-task resource lease expired; stale writes are prohibited.')


def heartbeat(job_id, token):
    with Session() as db:
        current = stamp()
        renewed = db.execute(update(JobLease).execution_options(synchronize_session=False).where(JobLease.job_id == job_id, JobLease.owner_token == token, JobLease.expires_at > current).values(expires_at=current + timedelta(seconds=duration())))
        resource_name = db.get(JobLease, job_id).resource_name
        if resource_name:
            capacity = db.execute(update(ResourceLease).execution_options(synchronize_session=False).where(ResourceLease.name == resource_name, ResourceLease.owner_token == token, ResourceLease.expires_at > current).values(expires_at=current + timedelta(seconds=duration())))
            if capacity.rowcount != 1:
                db.rollback()
                return False
        db.commit()
        return renewed.rowcount == 1


def release(job_id, token):
    with Session() as db:
        db.execute(update(ResourceLease).execution_options(synchronize_session=False).where(ResourceLease.owner_token == token).values(owner_token=None, expires_at=None))
        db.execute(update(JobLease).execution_options(synchronize_session=False).where(JobLease.job_id == job_id, JobLease.owner_token == token).values(owner_token=None, expires_at=None))
        db.commit()
