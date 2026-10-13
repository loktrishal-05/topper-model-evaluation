import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

Path('data').mkdir(exist_ok=True)
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./data/topper.db')
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False, 'timeout': 30} if DATABASE_URL.startswith('sqlite') else {}, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class ArtifactObject(Base):
    __tablename__ = 'artifact_objects'
    storage_key: Mapped[str] = mapped_column(String, primary_key=True)
    content: Mapped[bytes] = mapped_column(LargeBinary)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String)
    password: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default='reviewer')
    project_id: Mapped[str] = mapped_column(String, default='default')
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)


class LoginSession(Base):
    __tablename__ = 'sessions'
    token_hash: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    project_id: Mapped[str | None] = mapped_column(String, nullable=True)


class Project(Base):
    __tablename__ = 'projects'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Membership(Base):
    __tablename__ = 'memberships'
    project_id: Mapped[str] = mapped_column(ForeignKey('projects.id'), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), primary_key=True)
    role: Mapped[str] = mapped_column(String)


class LoginLimit(Base):
    __tablename__ = 'login_limits'
    key: Mapped[str] = mapped_column(String, primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Dataset(Base):
    __tablename__ = 'datasets'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, default='default')
    name: Mapped[str] = mapped_column(String)
    task: Mapped[str] = mapped_column(String)
    version: Mapped[int] = mapped_column(Integer, default=1)
    checksum: Mapped[str] = mapped_column(String)
    cases: Mapped[list] = mapped_column(JSON)
    health: Mapped[dict] = mapped_column(JSON)
    synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Model(Base):
    __tablename__ = 'models'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, default='default')
    name: Mapped[str] = mapped_column(String)
    provider: Mapped[str] = mapped_column(String)
    revision: Mapped[str] = mapped_column(String)
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Experiment(Base):
    __tablename__ = 'experiments'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, default='default')
    name: Mapped[str] = mapped_column(String)
    dataset_id: Mapped[str] = mapped_column(ForeignKey('datasets.id'))
    manifest: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String, default='queued')
    results: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Job(Base):
    __tablename__ = 'jobs'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), unique=True)
    status: Mapped[str] = mapped_column(String, default='queued')
    stage: Mapped[str] = mapped_column(String, default='Validate manifest')
    progress: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    cancelled: Mapped[bool] = mapped_column(Boolean, default=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    logs: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Rating(Base):
    __tablename__ = 'ratings'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'))
    case_id: Mapped[str] = mapped_column(String)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    presentation: Mapped[list] = mapped_column(JSON)
    choice: Mapped[str] = mapped_column(String)
    scores: Mapped[dict] = mapped_column(JSON)
    note: Mapped[str] = mapped_column(Text)
    submitted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (__import__('sqlalchemy').UniqueConstraint('experiment_id', 'case_id', 'reviewer_id'),)


class Failure(Base):
    __tablename__ = 'failures'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'))
    case_id: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    severity: Mapped[str] = mapped_column(String)
    evidence: Mapped[str] = mapped_column(Text)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Report(Base):
    __tablename__ = 'reports'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, default='default')
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'))
    snapshot: Mapped[dict] = mapped_column(JSON)
    checksum: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Audit(Base):
    __tablename__ = 'audit_events'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, default='default')
    actor: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    detail: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DatasetCase(Base):
    __tablename__ = 'dataset_cases'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    dataset_id: Mapped[str] = mapped_column(ForeignKey('datasets.id'), index=True)
    external_id: Mapped[str] = mapped_column(String)
    position: Mapped[int] = mapped_column(Integer)
    input: Mapped[str] = mapped_column(Text)
    reference: Mapped[str] = mapped_column(Text)
    tags: Mapped[list] = mapped_column(JSON)
    checksum: Mapped[str] = mapped_column(String)
    __table_args__ = (UniqueConstraint('dataset_id', 'external_id'),)


class Generation(Base):
    __tablename__ = 'generations'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), index=True)
    case_id: Mapped[str] = mapped_column(ForeignKey('dataset_cases.id'))
    model_id: Mapped[str] = mapped_column(ForeignKey('models.id'))
    side: Mapped[str] = mapped_column(String)
    seed: Mapped[int] = mapped_column(Integer)
    output: Mapped[str] = mapped_column(Text)
    checksum: Mapped[str] = mapped_column(String)
    provenance: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint('experiment_id', 'case_id', 'side', 'seed'),)


class MetricRecord(Base):
    __tablename__ = 'metric_records'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), index=True)
    generation_id: Mapped[str | None] = mapped_column(ForeignKey('generations.id'), nullable=True)
    metric: Mapped[str] = mapped_column(String)
    side: Mapped[str] = mapped_column(String)
    scope_case: Mapped[str] = mapped_column(String, default='')
    status: Mapped[str] = mapped_column(String)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    detail: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint('experiment_id', 'metric', 'side', 'scope_case'),)


class Artifact(Base):
    __tablename__ = 'artifacts'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String, index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey('experiments.id'), nullable=True)
    filename: Mapped[str] = mapped_column(String)
    storage_key: Mapped[str] = mapped_column(String, unique=True)
    sha256: Mapped[str] = mapped_column(String)
    media_type: Mapped[str] = mapped_column(String)
    size_bytes: Mapped[int] = mapped_column(Integer)
    metadata_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class JobLease(Base):
    __tablename__ = 'job_leases'
    job_id: Mapped[str] = mapped_column(ForeignKey('jobs.id'), primary_key=True)
    owner_token: Mapped[str | None] = mapped_column(String, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resource_name: Mapped[str | None] = mapped_column(String, nullable=True)


class ResourceLease(Base):
    __tablename__ = 'resource_leases'
    name: Mapped[str] = mapped_column(String, primary_key=True)
    owner_token: Mapped[str | None] = mapped_column(String, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HumanStudy(Base):
    __tablename__ = 'human_studies'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), unique=True)
    rubric: Mapped[dict] = mapped_column(JSON)
    sampling: Mapped[dict] = mapped_column(JSON)
    case_ids: Mapped[list] = mapped_column(JSON)
    checksum: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class RatingCorrection(Base):
    __tablename__ = 'rating_corrections'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    rating_id: Mapped[str] = mapped_column(ForeignKey('ratings.id'), index=True)
    revision: Mapped[int] = mapped_column(Integer)
    choice: Mapped[str] = mapped_column(String)
    scores: Mapped[dict] = mapped_column(JSON)
    note: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('rating_id', 'revision'),)


class Adjudication(Base):
    __tablename__ = 'adjudications'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), index=True)
    case_id: Mapped[str] = mapped_column(String)
    adjudicator_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    evidence_checksum: Mapped[str] = mapped_column(String)
    choice: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('experiment_id', 'case_id', 'evidence_checksum'),)


class GateException(Base):
    __tablename__ = 'gate_exceptions'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(ForeignKey('experiments.id'), index=True)
    approver_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    check_name: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(Text)
    policy_checksum: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('experiment_id', 'check_name', 'policy_checksum'),)
