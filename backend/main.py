import csv
import hashlib
import html
import io
import json
import os
import secrets
import time
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from types import SimpleNamespace
from typing import Literal
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import ValidationError
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from backend.database import Adjudication, Artifact, Audit, Dataset, DatasetCase, Experiment, Failure, GateException, Generation, HumanStudy, Job, LoginSession, LoginLimit, Membership, MetricRecord, Model, Project, Rating, RatingCorrection, Report, Session, User, engine
from backend.demo import PUBLIC_DEMO_CREDENTIALS, seed_demo
from backend.evaluation import METRICS, dataset_health, decision, digest, metric_contract
from backend.schemas import AdjudicationInput, CorrectionInput, DatasetInput, ExceptionInput, ExperimentInput, FailureInput, GateInput, LoginInput, MemberInput, MembershipInput, ModelInput, PasswordInput, ProjectInput, RatingInput, StudyInput
from backend.human_studies import adjudication_status, create_study, effective_ratings, weighted_agreement
from backend.worker import enqueue, recover, start_dispatcher
from backend.artifact_storage import create_store, validate_upload, verified_download
from backend.artifact_signing import issue as issue_ticket, load_key, verify as verify_ticket
from backend.evidence_records import backfill_all, materialized_cases, sync_dataset, sync_generations
from backend.schema import HEAD, require_current_schema, upgrade_database
from backend.request_limits import BodyLimitMiddleware
from backend.assistant import router as assistant_router

DEMO = os.getenv('DEMO_MODE', 'true').lower() == 'true'
PUBLIC_DEMO = os.getenv('PUBLIC_DEMO_ENABLED', 'false').lower() == 'true'
ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:3000')
SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
login_attempts = defaultdict(list)


def uid():
    return str(uuid4())


def password_hash(password):
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 310000).hex()
    return f'{salt}${key}'


def verify_password(password, stored):
    salt, key = stored.split('$')
    actual = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 310000).hex()
    return secrets.compare_digest(key, actual)


@asynccontextmanager
async def lifespan(app):
    if DEMO or os.getenv('AUTO_MIGRATE', 'false').lower() == 'true':
        upgrade_database(engine, allow_legacy_adoption=DEMO)
    else:
        require_current_schema(engine)
    app.state.artifact_store = create_store()
    app.state.artifact_signing_key = load_key(DEMO)
    with Session() as db:
        if not DEMO and db.scalar(select(User).where(User.email.in_(['demo@topper.local', 'reviewer@topper.local']))):
            raise RuntimeError('Development accounts detected. Use a separate database before disabling DEMO_MODE for deployment.')
        fresh_bootstrap = not db.scalar(select(User))
        if fresh_bootstrap:
            email = 'demo@topper.local' if DEMO else os.getenv('BOOTSTRAP_EMAIL')
            password = 'topper-demo-2026' if DEMO else os.getenv('BOOTSTRAP_PASSWORD')
            if not email or not password or len(password) < 12 or password == 'replace-with-a-long-unique-password':
                raise RuntimeError('Set unique BOOTSTRAP_EMAIL and BOOTSTRAP_PASSWORD (12+ characters).')
            db.add(User(id=uid(), email=email.lower(), name='Demo researcher' if DEMO else 'Workspace owner', password=password_hash(password), role='owner'))
            if DEMO:
                db.add(User(id=uid(), email='reviewer@topper.local', name='Independent reviewer', password=password_hash('topper-review-2026'), role='reviewer'))
            db.commit()
        if DEMO:
            seed_demo(db)
        db.flush()
        if fresh_bootstrap:
            for account in db.scalars(select(User)):
                if not db.get(Project, account.project_id):
                    db.add(Project(id=account.project_id, name='Evaluation lab'))
                    db.flush()
                db.add(Membership(project_id=account.project_id, user_id=account.id, role=account.role))
        visitor = db.scalar(select(User).where(User.email == PUBLIC_DEMO_CREDENTIALS['email']))
        if PUBLIC_DEMO and not visitor:
            db.add(Project(id='public-demo', name='Public demo · sample data only'))
            visitor = User(id=uid(), email=PUBLIC_DEMO_CREDENTIALS['email'], name='Demo visitor', password=password_hash(PUBLIC_DEMO_CREDENTIALS['password']), role='owner', project_id='public-demo')
            db.add(visitor)
            db.flush()
            db.add(Membership(project_id='public-demo', user_id=visitor.id, role='owner'))
            seed_demo(db, 'public-demo')
        if visitor:
            visitor.disabled = not PUBLIC_DEMO
        backfill_all(db)
        db.commit()
    recover()
    dispatch_stop = start_dispatcher() if os.getenv('ENABLE_DISPATCHER', 'true').lower() == 'true' else None
    try:
        yield
    finally:
        if dispatch_stop:
            dispatch_stop.set()


app = FastAPI(title='TOPPER Evidence API', version='0.3.0', lifespan=lifespan)
app.include_router(assistant_router)
app.add_middleware(CORSMiddleware, allow_origins=[ORIGIN], allow_credentials=True, allow_methods=['GET', 'POST'], allow_headers=['Content-Type'])
app.add_middleware(BodyLimitMiddleware)


@app.middleware('http')
async def safety_headers(request: Request, call_next):
    if request.method not in ['GET', 'HEAD', 'OPTIONS']:
        origin = request.headers.get('origin')
        if origin and origin != ORIGIN:
            return Response('Untrusted request origin.', status_code=403)
        if request.headers.get('sec-fetch-site') == 'cross-site' and not origin:
            return Response('Cross-site request rejected.', status_code=403)
        length = request.headers.get('content-length')
        if length:
            try:
                if int(length) > 12 * 1024 * 1024:
                    return Response('Upload exceeds the 12 MB limit.', status_code=413)
            except ValueError:
                return Response('Invalid Content-Length.', status_code=400)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Cache-Control'] = 'no-store'
    return response


def database():
    with Session() as db:
        yield db


def current_user(request: Request, db=Depends(database)):
    token = request.cookies.get('topper_session', '')
    session = db.get(LoginSession, hashlib.sha256(token.encode()).hexdigest())
    if not session:
        raise HTTPException(401, 'Sign in to continue.')
    expiry = session.expires.replace(tzinfo=timezone.utc)
    if expiry < datetime.now(timezone.utc):
        raise HTTPException(401, 'Your session expired. Sign in again.')
    user = db.get(User, session.user_id)
    if not user or user.disabled:
        raise HTTPException(401, 'Account no longer exists.')
    if user.email == PUBLIC_DEMO_CREDENTIALS['email'] and request.method == 'POST' and (request.url.path in ['/api/auth/password', '/api/auth/revoke-sessions', '/api/projects', '/api/projects/memberships'] or request.url.path.startswith('/api/members')):
        raise HTTPException(403, 'Public demo account settings are fixed so everyone can keep using the demo.')
    membership = db.get(Membership, (session.project_id or user.project_id, user.id))
    if not membership:
        raise HTTPException(403, 'Project membership was revoked. Sign in to an authorized project.')
    return SimpleNamespace(__table__=User.__table__, **{column.name: getattr(user, column.name) for column in User.__table__.columns if column.name not in ['role', 'project_id']}, role=membership.role, project_id=membership.project_id)


def owner(user=Depends(current_user)):
    if user.role != 'owner':
        raise HTTPException(403, 'Only workspace owners can perform this action.')
    return user


def scoped(db, entity, object_id, user):
    obj = db.get(entity, object_id)
    if not obj or obj.project_id != user.project_id:
        raise HTTPException(404, 'Resource not found in this workspace.')
    return obj


def audit(db, user, action, detail):
    db.add(Audit(id=uid(), project_id=user.project_id, actor=user.name, action=action, detail=detail))


def serialize(obj, exclude=()):
    result = {}
    for column in obj.__table__.columns:
        if column.name in exclude:
            continue
        value = getattr(obj, column.name)
        # SQLite strips tzinfo from UTC timestamps; never send ambiguous local times.
        if isinstance(value, datetime) and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        result[column.name] = value
    return result


def lock_evidence(db, experiment):
    # Serialize publication and human evidence changes on SQLite and PostgreSQL.
    db.execute(update(Experiment).where(Experiment.id == experiment.id).values(name=Experiment.name))
    db.refresh(experiment)


def evidence(db, experiment):
    ratings = db.scalars(select(Rating).where(Rating.experiment_id == experiment.id)).all()
    failures = db.scalars(select(Failure).where(Failure.experiment_id == experiment.id)).all()
    return ratings, failures


def summary(db, experiment):
    ratings, failures = evidence(db, experiment)
    job = db.scalar(select(Job).where(Job.experiment_id == experiment.id))
    results = {key: value for key, value in experiment.results.items() if key in ['metrics', 'slices', 'coverage', 'environment', 'uncertainty']}
    return {**serialize(experiment, ('manifest', 'results')), 'results': results, 'manifest': {key: value for key, value in experiment.manifest.items() if key not in ['cases', 'artifacts']}, 'case_count': len(experiment.manifest['cases']), 'decision': governed_decision(db, experiment), 'job': serialize(job) if job else None}


def governed_decision(db, experiment, policy=None):
    ratings, failures = evidence(db, experiment)
    effective = effective_ratings(db, ratings)
    result = decision(experiment, effective, failures, policy)
    unresolved = [item for item in adjudication_status(db, experiment.id, effective) if not item['resolved']]
    result['checks'].append({'name': 'Consequential human disagreements', 'status': 'FAIL' if unresolved else 'PASS', 'detail': f'{len(unresolved)} cases require independent adjudication.'})
    exceptions = [] if policy is not None else db.scalars(select(GateException).where(GateException.experiment_id == experiment.id, GateException.policy_checksum == digest(experiment.manifest['gates']))).all()
    exception_names = {item.check_name for item in exceptions}
    failures = [check for check in result['checks'] if check['status'] == 'FAIL']
    result['verdict'] = 'FAIL' if any(check['name'] not in exception_names for check in failures) else 'CONDITIONAL PASS' if failures else 'PASS'
    result['exceptions'] = [{**serialize(item), 'approver': db.get(User, item.approver_id).name, 'policy': experiment.manifest['gates']} for item in exceptions]
    return result


@app.get('/api/health')
def health():
    return {'status': 'ok', 'version': '0.3.0', 'demo_mode': DEMO, 'public_demo': PUBLIC_DEMO, 'demo_credentials': PUBLIC_DEMO_CREDENTIALS if PUBLIC_DEMO else None, 'worker': os.getenv('WORKER_BACKEND', 'local'), 'capabilities': METRICS, 'schema_revision': HEAD, 'artifact_backend': app.state.artifact_store.kind}


@app.get('/api/system')
def system_status(user=Depends(owner), db=Depends(database)):
    from backend.operations import status
    return status(db, user.project_id, app.state.artifact_store)


@app.get('/api/ready')
def ready(db=Depends(database)):
    from sqlalchemy import text
    import tempfile
    try:
        db.execute(text('SELECT 1'))
        require_current_schema(engine)
        store = app.state.artifact_store
        if store.kind == 's3':
            store.client.head_bucket(Bucket=store.bucket)
        elif store.kind == 'database':
            store.check_ready()
        else:
            with tempfile.TemporaryFile(dir=store.root) as probe:
                probe.write(b'ready')
                probe.flush()
        if os.getenv('WORKER_BACKEND', 'local') == 'celery':
            from redis import Redis
            Redis.from_url(os.environ['REDIS_URL'], socket_connect_timeout=2, socket_timeout=2).ping()
    except Exception:
        # Dependency details can contain credentials; keep them out of public responses.
        return Response('{"status":"unavailable"}', status_code=503, media_type='application/json')
    return {'status': 'ready', 'schema_revision': HEAD}


@app.post('/api/auth/login')
def login(body: LoginInput, request: Request, response: Response, db=Depends(database)):
    address = request.client.host if request.client else 'unknown'
    stamp = time.monotonic()
    recent = [item for item in login_attempts[address] if stamp - item < 60]
    login_attempts[address] = recent
    if len(recent) >= 10:
        raise HTTPException(429, 'Too many attempts. Wait one minute before trying again.')
    recent.append(stamp)
    # Shared counters limit all API processes without storing plaintext addresses.
    window = int(time.time()) // 60
    for value in [address, body.email.lower()]:
        key = hashlib.sha256(f'{window}:{value}'.encode()).hexdigest()
        incremented = db.execute(update(LoginLimit).where(LoginLimit.key == key).values(attempts=LoginLimit.attempts + 1))
        if not incremented.rowcount:
            try:
                with db.begin_nested():
                    db.add(LoginLimit(key=key, attempts=1, expires=datetime.now(timezone.utc) + timedelta(minutes=2)))
                    db.flush()
            except IntegrityError:
                db.execute(update(LoginLimit).where(LoginLimit.key == key).values(attempts=LoginLimit.attempts + 1))
        count = db.get(LoginLimit, key).attempts
        db.commit()
        if count > 10:
            raise HTTPException(429, 'Too many attempts. Wait one minute before trying again.')
    db.execute(delete(LoginLimit).where(LoginLimit.expires < datetime.now(timezone.utc)))
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or user.disabled or not verify_password(body.password, user.password):
        raise HTTPException(401, 'Email or password is incorrect.')
    membership = db.get(Membership, (user.project_id, user.id)) or db.scalar(select(Membership).where(Membership.user_id == user.id))
    if not membership:
        raise HTTPException(403, 'This account has no active project memberships.')
    token = secrets.token_urlsafe(48)
    db.add(LoginSession(token_hash=hashlib.sha256(token.encode()).hexdigest(), user_id=user.id, project_id=membership.project_id, expires=datetime.now(timezone.utc) + timedelta(hours=12)))
    audit(db, user, 'Signed in', user.email)
    db.commit()
    response.set_cookie('topper_session', token, httponly=True, secure=SECURE, samesite='strict', max_age=43200, path='/')
    return {**serialize(user, ('password',)), 'project_id': membership.project_id, 'role': membership.role, 'public_demo': user.email == PUBLIC_DEMO_CREDENTIALS['email']}


@app.get('/api/auth/me')
def me(user=Depends(current_user)):
    return {**serialize(user, ('password',)), 'public_demo': user.email == PUBLIC_DEMO_CREDENTIALS['email']}


@app.post('/api/auth/password')
def change_password(body: PasswordInput, user=Depends(current_user), db=Depends(database)):
    account = db.get(User, user.id)
    if not verify_password(body.current_password, account.password):
        raise HTTPException(403, 'Current password is incorrect.')
    account.password = password_hash(body.new_password)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    audit(db, user, 'Password changed', 'All sessions revoked; sign in again.')
    db.commit()
    return {'ok': True}


@app.post('/api/auth/revoke-sessions')
def revoke_sessions(user=Depends(current_user), db=Depends(database)):
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    audit(db, user, 'Sessions revoked', 'All account sessions revoked.')
    db.commit()
    return {'ok': True}


@app.get('/api/projects')
def projects(user=Depends(current_user), db=Depends(database)):
    return {'projects': [{**serialize(project), 'role': membership.role} for project, membership in db.execute(select(Project, Membership).join(Membership).where(Membership.user_id == user.id))]}


@app.post('/api/projects')
def new_project(body: ProjectInput, user=Depends(owner), db=Depends(database)):
    project = Project(id=uid(), name=body.name)
    db.add(project)
    db.flush()
    db.add(Membership(project_id=project.id, user_id=user.id, role='owner'))
    audit(db, user, 'Project created', project.name)
    db.commit()
    return serialize(project)


@app.post('/api/projects/{project_id}/select')
def select_project(project_id: str, request: Request, user=Depends(current_user), db=Depends(database)):
    membership = db.get(Membership, (project_id, user.id))
    if not membership:
        raise HTTPException(404, 'Authorized project not found.')
    session = db.get(LoginSession, hashlib.sha256(request.cookies.get('topper_session', '').encode()).hexdigest())
    session.project_id = project_id
    db.commit()
    return {'ok': True, 'role': membership.role, 'project_id': project_id}


@app.post('/api/projects/memberships')
def set_membership(body: MembershipInput, user=Depends(owner), db=Depends(database)):
    account = db.scalar(select(User).where(User.email == body.email.lower(), User.disabled == False))
    if not account:
        raise HTTPException(404, 'Active account not found. Create its account first.')
    # Serialize owner changes, including concurrent demotions, on the project row.
    db.execute(update(Project).where(Project.id == user.project_id).values(name=Project.name))
    membership = db.get(Membership, (user.project_id, account.id))
    if membership and membership.role == 'owner' and body.role != 'owner':
        owners = db.scalars(select(Membership).where(Membership.project_id == user.project_id, Membership.role == 'owner')).all()
        if len(owners) <= 1:
            raise HTTPException(409, 'A project must retain an owner.')
    if membership:
        membership.role = body.role
    else:
        db.add(Membership(project_id=user.project_id, user_id=account.id, role=body.role))
    audit(db, user, 'Membership updated', f'{account.email}: {body.role}')
    db.commit()
    return {'ok': True}


@app.post('/api/members/{member_id}/revoke')
def revoke_membership(member_id: str, user=Depends(owner), db=Depends(database)):
    if member_id == user.id:
        raise HTTPException(409, 'Ask another owner to revoke your membership.')
    db.execute(update(Project).where(Project.id == user.project_id).values(name=Project.name))
    membership = db.get(Membership, (user.project_id, member_id))
    if not membership:
        raise HTTPException(404, 'Member not found in this project.')
    db.delete(membership)
    db.execute(delete(LoginSession).where(LoginSession.user_id == member_id, LoginSession.project_id == user.project_id))
    audit(db, user, 'Membership revoked', member_id)
    db.commit()
    return {'ok': True}


@app.post('/api/auth/logout')
def logout(request: Request, response: Response, user=Depends(current_user), db=Depends(database)):
    session = db.get(LoginSession, hashlib.sha256(request.cookies.get('topper_session', '').encode()).hexdigest())
    if session:
        db.delete(session)
        db.commit()
    response.delete_cookie('topper_session', path='/')
    return {'ok': True}


@app.get('/api/workspace')
def workspace(user=Depends(current_user), db=Depends(database)):
    if user.role == 'reviewer':
        return {'name': db.get(Project, user.project_id).name, 'datasets': [], 'models': [], 'experiments': [], 'reports': [], 'audit': [], 'members': [], 'capabilities': {}, 'demo_mode': DEMO}
    datasets = db.scalars(select(Dataset).where(Dataset.project_id == user.project_id).order_by(Dataset.created_at.desc())).all()
    models = db.scalars(select(Model).where(Model.project_id == user.project_id).order_by(Model.created_at.desc())).all()
    experiments = db.scalars(select(Experiment).where(Experiment.project_id == user.project_id).order_by(Experiment.created_at.desc())).all()
    reports = db.scalars(select(Report).where(Report.project_id == user.project_id).order_by(Report.created_at.desc())).all()
    events = db.scalars(select(Audit).where(Audit.project_id == user.project_id).order_by(Audit.created_at.desc()).limit(30)).all()
    members = db.execute(select(User, Membership).join(Membership, Membership.user_id == User.id).where(Membership.project_id == user.project_id)).all()
    return {'name': db.get(Project, user.project_id).name, 'datasets': [serialize(d, ('cases',)) for d in datasets], 'models': [serialize(m) for m in models], 'experiments': [summary(db, e) for e in experiments], 'reports': [serialize(r, ('snapshot',)) for r in reports], 'audit': [serialize(a) for a in events], 'members': [{**serialize(account, ('password',)), 'role': membership.role} for account, membership in members] if user.role == 'owner' else [], 'capabilities': METRICS, 'demo_mode': DEMO or user.email == PUBLIC_DEMO_CREDENTIALS['email']}


def save_dataset(body, user, db):
    cases = [case.model_dump() for case in body.cases]
    if body.task == 'text-to-image':
        from backend.image_evaluation import freeze_artifacts
        try:
            freeze_artifacts(db, cases, user.project_id, require_outputs=False)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    previous = db.scalars(select(Dataset).where(Dataset.project_id == user.project_id, Dataset.name == body.name)).all()
    health = dataset_health(cases)
    if body.reference_collection:
        health['reference_collection'] = body.reference_collection.model_dump()
    dataset = Dataset(id=uid(), project_id=user.project_id, name=body.name, task=body.task, version=max([d.version for d in previous], default=0) + 1, checksum=digest(cases), cases=cases, health=health, synthetic=body.synthetic)
    db.add(dataset)
    db.flush()
    sync_dataset(db, dataset)
    audit(db, user, 'Dataset imported', f'{body.name}: {len(cases)} cases, version {dataset.version}')
    db.commit()
    return serialize(dataset, ('cases',))


@app.post('/api/datasets')
def create_dataset(body: DatasetInput, user=Depends(owner), db=Depends(database)):
    return save_dataset(body, user, db)


@app.post('/api/datasets/import')
async def import_dataset(name: str = Form(...), task: str = Form('summarization'), file: UploadFile = File(...), user=Depends(owner), db=Depends(database)):
    data = await file.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, 'Dataset exceeds 8 MB. Split it into a smaller benchmark.')
    try:
        text = data.decode('utf-8-sig')
        filename = (file.filename or '').lower()
        if filename.endswith('.csv'):
            cases = list(csv.DictReader(io.StringIO(text)))
            for case in cases:
                case['tags'] = [t.strip() for t in case.get('tags', '').split('|') if t.strip()]
                for key in ['baseline', 'candidate']:
                    if key in case and case[key] == '':
                        case[key] = None
                if 'reference_artifacts' in case:
                    case['reference_artifacts'] = [value.strip() for value in case['reference_artifacts'].split('|') if value.strip()]
                for key in ['baseline_artifact', 'candidate_artifact']:
                    if key in case and not case[key]:
                        case[key] = None
        elif filename.endswith('.jsonl'):
            cases = [json.loads(line) for line in text.splitlines() if line.strip()]
        elif filename.endswith('.json'):
            cases = json.loads(text)
        else:
            raise ValueError('Use a .jsonl, .json, or .csv file.')
        body = DatasetInput(**({'name': name, 'task': task, **cases} if isinstance(cases, dict) else {'name': name, 'task': task, 'cases': cases}))
    except (ValueError, UnicodeError, ValidationError) as exc:
        raise HTTPException(422, f'Import validation failed: {str(exc)[:1800]}') from exc
    return save_dataset(body, user, db)


@app.get('/api/datasets/{dataset_id}')
def get_dataset(dataset_id: str, user=Depends(owner), db=Depends(database)):
    return serialize(scoped(db, Dataset, dataset_id, user))


@app.post('/api/models')
def create_model(body: ModelInput, user=Depends(owner), db=Depends(database)):
    try:
        encoded_config = json.dumps(body.config, allow_nan=False)
    except ValueError as exc:
        raise HTTPException(422, 'Generation configuration must contain finite JSON values.') from exc
    if len(encoded_config) > 10000:
        raise HTTPException(422, 'Generation configuration is too large.')
    def contains_secret(value):
        if isinstance(value, dict):
            return any(any(word in key.lower() for word in ['secret', 'password', 'api_key', 'access_token', 'auth_token']) or contains_secret(item) for key, item in value.items())
        if isinstance(value, list):
            return any(contains_secret(item) for item in value)
        return False
    if contains_secret(body.config):
        raise HTTPException(422, 'Do not store credentials in model configuration.')
    model = Model(id=uid(), project_id=user.project_id, **body.model_dump())
    if model.provider in ['huggingface-text', 'huggingface-image']:
        from backend.generation import validate_model
        try:
            validate_model(model)
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, str(exc)) from exc
    db.add(model)
    audit(db, user, 'Model registered', f'{body.name} @ {body.revision}')
    db.commit()
    return serialize(model)


@app.post('/api/experiments')
def create_experiment(body: ExperimentInput, user=Depends(owner), db=Depends(database)):
    dataset = scoped(db, Dataset, body.dataset_id, user)
    baseline = scoped(db, Model, body.baseline_id, user)
    candidate = scoped(db, Model, body.candidate_id, user)
    image_task = dataset.task == 'text-to-image'
    allowed = {'clipscore', 'fid', 'inception'} if image_task else {'bleu', 'rouge1', 'rouge2', 'rougeL', 'bertscore'}
    if not set(body.metrics).issubset(allowed):
        raise HTTPException(422, 'Metric input type does not match the dataset task.')
    if body.output_source == 'generate':
        from backend.generation import validate_model
        for model in [baseline, candidate]:
            try:
                validate_model(model)
                if model.provider != ('huggingface-image' if image_task else 'huggingface-text'):
                    raise ValueError('The generation adapter must match the dataset task.')
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
        if body.baseline_outputs is not None or body.candidate_outputs is not None:
            raise HTTPException(422, 'Choose imported outputs or generation, not both.')
    cases = [dict(case) for case in dataset.cases]
    case_ids = {case['id'] for case in cases}
    for side, outputs in [('baseline', body.baseline_outputs), ('candidate', body.candidate_outputs)]:
        if body.output_source == 'generate':
            for case in cases:
                case[side] = None
                case[f'{side}_artifact'] = None
            continue
        field = f'{side}_artifact' if image_task else side
        if outputs is not None:
            mapping = {item.id: item.output for item in outputs}
            if len(mapping) != len(outputs) or set(mapping) != case_ids:
                raise HTTPException(422, f'{side} output IDs must match every dataset case exactly once.')
            for case in cases:
                case[field] = mapping[case['id']]
        if any(case.get(field) is None for case in cases):
            raise HTTPException(422, f'Missing {side} outputs. Import a matching output file or include outputs in the dataset.')
    if not set(body.gates.protected_slices).issubset(dataset.health['slices']):
        raise HTTPException(422, 'Protected slices must exist in the selected dataset.')
    manifest = {'schema_version': 1, 'dataset': {**serialize(dataset, ('cases', 'health', 'created_at')), 'synthetic': dataset.synthetic}, 'baseline': serialize(baseline, ('created_at',)), 'candidate': serialize(candidate, ('created_at',)), 'cases': cases, 'metrics': body.metrics, 'seed': body.seed, 'gates': body.gates.model_dump(), 'rubric_version': 'faithfulness-clarity-v1', 'outputs_checksum': digest(cases)}
    # Pin implementation settings before hashing the frozen scientific contract.
    manifest['metric_contract'] = metric_contract(body.metrics)
    manifest['output_source'] = body.output_source
    manifest['created_by'] = user.id
    if body.output_source == 'generate':
        from backend.generation import generation_contract
        try:
            manifest['generation_contract'] = generation_contract(image_task)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(422, str(exc)) from exc
    manifest['rubric_version'] = 'image-alignment-quality-v1' if image_task else 'faithfulness-clarity-v1'
    if image_task:
        from backend.image_evaluation import freeze_artifacts
        try:
            manifest['artifacts'] = freeze_artifacts(db, cases, user.project_id, require_outputs=body.output_source == 'import')
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        manifest['reference_collection'] = dataset.health.get('reference_collection', {})
    manifest['uncertainty_contract'] = {'method': 'metric-specific paired uncertainty' if image_task else 'paired percentile bootstrap', 'resamples': 250, 'confidence': 0.95, 'case_pairing': 'single generation per model per case'}
    if image_task:
        from backend.ml_metrics import inception_contract
        manifest['uncertainty_contract']['collection'] = inception_contract()['uncertainty']
    manifest['checksum'] = digest({key: value for key, value in manifest.items() if key != 'checksum'})
    experiment = Experiment(id=uid(), project_id=user.project_id, name=body.name, dataset_id=dataset.id, manifest=manifest)
    db.add(experiment)
    db.flush()
    sync_generations(db, experiment)
    db.add(Job(id=uid(), experiment_id=experiment.id))
    audit(db, user, 'Experiment frozen', f'{body.name}; manifest {manifest["checksum"][:12]}')
    db.commit()
    enqueue(experiment.id)
    return summary(db, experiment)


@app.get('/api/experiments/{experiment_id}')
def get_experiment(experiment_id: str, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    ratings, failures = evidence(db, experiment)
    study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
    return {**summary(db, experiment), 'results': experiment.results, 'study': serialize(study) if study else None, 'cases': materialized_cases(db, experiment), 'failures': [serialize(f) for f in failures], 'human': human_summary(ratings, db), 'adjudication': adjudication_status(db, experiment.id, effective_ratings(db, ratings))}


@app.get('/api/experiments/{experiment_id}/manifest')
def manifest(experiment_id: str, user=Depends(owner), db=Depends(database)):
    return scoped(db, Experiment, experiment_id, user).manifest


@app.post('/api/experiments/{experiment_id}/cancel')
def cancel(experiment_id: str, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    job = db.scalar(select(Job).where(Job.experiment_id == experiment.id))
    if experiment.status not in ['queued', 'running']:
        raise HTTPException(409, 'Only queued or running evaluations can be cancelled.')
    job.cancelled = True
    audit(db, user, 'Cancellation requested', experiment.name)
    db.commit()
    return {'ok': True}


@app.post('/api/experiments/{experiment_id}/retry')
def retry(experiment_id: str, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    if experiment.status not in ['failed', 'cancelled']:
        raise HTTPException(409, 'Only failed or cancelled evaluations can be retried.')
    job = db.scalar(select(Job).where(Job.experiment_id == experiment.id))
    job.cancelled = False
    job.status = experiment.status = 'queued'
    job.progress = 0
    audit(db, user, 'Evaluation retried', experiment.name)
    db.commit()
    enqueue(experiment.id)
    return {'ok': True}


def human_summary(ratings, db=None):
    ratings = effective_ratings(db, ratings) if db is not None else ratings
    submitted = [r for r in ratings if r.submitted]
    votes = Counter()
    by_case = defaultdict(list)
    for rating in submitted:
        winner = rating.presentation[0 if rating.choice == 'A' else 1] if rating.choice in ['A', 'B'] else rating.choice
        votes[winner] += 1
        by_case[rating.case_id].append(winner)
    pairs = [(a, b) for values in by_case.values() for i, a in enumerate(values) for b in values[i + 1:]]
    agreement = sum(a == b for a, b in pairs) / len(pairs) if pairs else None
    criterion_agreement = {}
    for criterion in ['faithfulness', 'clarity']:
        comparisons = []
        for case_id in by_case:
            group = [r for r in submitted if r.case_id == case_id]
            for i, first in enumerate(group):
                for second in group[i + 1:]:
                    for side in ['baseline', 'candidate']:
                        first_letter = 'A' if first.presentation[0] == side else 'B'
                        second_letter = 'A' if second.presentation[0] == side else 'B'
                        comparisons.append(first.scores[f'{first_letter}_{criterion}'] == second.scores[f'{second_letter}_{criterion}'])
        criterion_agreement[criterion] = sum(comparisons) / len(comparisons) if comparisons else None
    return {'submitted': len(submitted), 'reviewers': len({r.reviewer_id for r in submitted}), 'cases': len(by_case), 'votes': dict(votes), 'pairwise_agreement': agreement, 'criterion_exact_agreement': criterion_agreement, 'weighted_agreement': weighted_agreement(ratings), 'agreement_pairs': len(pairs), 'disagreements': [case_id for case_id, values in by_case.items() if len(set(values)) > 1], 'sampling': 'Frozen stratified study; descriptive reviewer results, not a population preference estimate.'}


@app.get('/api/review/inbox')
def review_inbox(user=Depends(current_user), db=Depends(database)):
    experiments = db.scalars(select(Experiment).where(Experiment.project_id == user.project_id, Experiment.status == 'complete')).all()
    tasks = []
    for experiment in experiments:
        study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
        if not study:
            continue
        own = db.scalars(select(Rating).where(Rating.experiment_id == experiment.id, Rating.reviewer_id == user.id)).all()
        done = {rating.case_id for rating in own if rating.submitted}
        for index, case in enumerate(experiment.manifest['cases']):
            if case['id'] in study.case_ids and case['id'] not in done:
                tasks.append({'experiment_id': experiment.id, 'case_id': case['id'], 'label': f'Study {experiment.id[:6]} · case {index + 1}', 'synthetic': experiment.manifest['dataset'].get('synthetic', False)})
    db.commit()
    return {'tasks': tasks, 'completed': db.scalar(select(__import__('sqlalchemy').func.count()).select_from(Rating).join(Experiment, Experiment.id == Rating.experiment_id).where(Experiment.project_id == user.project_id, Rating.reviewer_id == user.id, Rating.submitted == True))}


@app.post('/api/review/{experiment_id}/{case_id:path}')
def assignment(experiment_id: str, case_id: str, user=Depends(current_user), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    if experiment.status != 'complete':
        raise HTTPException(409, 'Review opens after evaluation completes.')
    case = next((c for c in materialized_cases(db, experiment) if c['id'] == case_id), None)
    if not case:
        raise HTTPException(404, 'Case not found.')
    study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
    if not study:
        raise HTTPException(409, 'An owner must freeze the human study before assigning reviews.')
    if case_id not in study.case_ids:
        raise HTTPException(404, 'Case is not part of the frozen human-study sample.')
    rating = db.scalar(select(Rating).where(Rating.experiment_id == experiment_id, Rating.case_id == case_id, Rating.reviewer_id == user.id))
    if not rating:
        order = ['baseline', 'candidate']
        secrets.SystemRandom().shuffle(order)
        rating = Rating(id=uid(), experiment_id=experiment_id, case_id=case_id, reviewer_id=user.id, presentation=order, choice='', scores={}, note='')
        db.add(rating)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            rating = db.scalar(select(Rating).where(Rating.experiment_id == experiment_id, Rating.case_id == case_id, Rating.reviewer_id == user.id))
    if rating.submitted:
        raise HTTPException(409, 'This judgment has already been submitted and is immutable.')
    db.commit()
    return blind_case(db, experiment, rating)


@app.post('/api/review/submit')
def submit_rating(body: RatingInput, user=Depends(current_user), db=Depends(database)):
    rating = db.get(Rating, body.assignment_id)
    if not rating or rating.reviewer_id != user.id:
        raise HTTPException(404, 'Assignment not found.')
    lock_evidence(db, scoped(db, Experiment, rating.experiment_id, user))
    db.refresh(rating)
    if rating.submitted:
        raise HTTPException(409, 'Submitted ratings cannot be overwritten.')
    claimed = db.execute(update(Rating).where(Rating.id == rating.id, Rating.submitted == False).values(choice=body.choice, scores=body.scores, note=body.note, submitted=True))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, 'A concurrent request already submitted this judgment.')
    study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == rating.experiment_id))
    audit(db, user, 'Blind judgment submitted', f'Case {rating.case_id}; rubric {study.rubric["version"]}')
    db.commit()
    return {'ok': True}


@app.post('/api/experiments/{experiment_id}/failures')
def add_failure(experiment_id: str, body: FailureInput, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    lock_evidence(db, experiment)
    if body.case_id not in {c['id'] for c in experiment.manifest['cases']}:
        raise HTTPException(422, 'Case is not part of this experiment.')
    failure = Failure(id=uid(), experiment_id=experiment.id, **body.model_dump())
    db.add(failure)
    audit(db, user, 'Failure labeled', f'{body.case_id}: {body.category} / {body.severity}')
    db.commit()
    return serialize(failure)


@app.post('/api/failures/{failure_id}/resolve')
def resolve_failure(failure_id: str, user=Depends(owner), db=Depends(database)):
    failure = db.get(Failure, failure_id)
    if not failure:
        raise HTTPException(404, 'Failure not found.')
    lock_evidence(db, scoped(db, Experiment, failure.experiment_id, user))
    db.refresh(failure)
    failure.resolved = True
    audit(db, user, 'Failure resolved', f'{failure.case_id}: {failure.category}')
    db.commit()
    return {'ok': True}


@app.post('/api/experiments/{experiment_id}/gate-preview')
def gate_preview(experiment_id: str, body: GateInput, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    ratings, failures = evidence(db, experiment)
    return {**governed_decision(db, experiment, body.model_dump()), 'preview_only': True}


@app.post('/api/experiments/{experiment_id}/publish')
def publish(experiment_id: str, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    lock_evidence(db, experiment)
    if experiment.status != 'complete':
        raise HTTPException(409, 'Finish evaluation before publishing a snapshot.')
    ratings, failures = evidence(db, experiment)
    study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
    snapshot = {'schema_version': 1, 'experiment_id': experiment.id, 'name': experiment.name, 'manifest': experiment.manifest, 'results': experiment.results, 'case_evidence': materialized_cases(db, experiment), 'generations': [serialize(g) for g in db.scalars(select(Generation).where(Generation.experiment_id == experiment.id))], 'decision': governed_decision(db, experiment), 'human': human_summary(ratings, db), 'ratings': [serialize(r) for r in ratings if r.submitted], 'effective_ratings': [vars(r) for r in effective_ratings(db, ratings) if r.submitted], 'rating_corrections': [serialize(c) for c in db.scalars(select(RatingCorrection).where(RatingCorrection.rating_id.in_([r.id for r in ratings])))], 'adjudications': [serialize(a) for a in db.scalars(select(Adjudication).where(Adjudication.experiment_id == experiment.id))], 'study': serialize(study) if study else None, 'failures': [serialize(f) for f in failures], 'published_by': user.name, 'published_at': datetime.now(timezone.utc).isoformat()}
    snapshot = json.loads(json.dumps(snapshot, default=str))
    attached = db.scalars(select(Artifact).where(Artifact.experiment_id == experiment.id, Artifact.project_id == user.project_id)).all()
    snapshot['artifacts'] = json.loads(json.dumps([serialize(item, ('storage_key',)) for item in attached], default=str))
    report = Report(id=uid(), project_id=user.project_id, experiment_id=experiment.id, snapshot=snapshot, checksum=digest(snapshot))
    db.add(report)
    audit(db, user, 'Report published', f'{experiment.name}: {snapshot["decision"]["verdict"]}')
    db.commit()
    return serialize(report, ('snapshot',))


@app.get('/api/reports/{report_id}')
def report_json(report_id: str, user=Depends(owner), db=Depends(database)):
    return serialize(scoped(db, Report, report_id, user))


@app.get('/api/reports/{report_id}/pdf')
def report_pdf(report_id: str, user=Depends(owner), db=Depends(database)):
    from backend.pdf_reports import render
    report = scoped(db, Report, report_id, user)
    try:
        content = render(report)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return Response(content, media_type='application/pdf', headers={'Content-Disposition': f'attachment; filename="topper-{report.id}.pdf"'})


@app.post('/api/experiments/{experiment_id}/study')
def setup_study(experiment_id: str, body: StudyInput, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    lock_evidence(db, experiment)
    if db.scalar(select(Rating).where(Rating.experiment_id == experiment.id)):
        raise HTTPException(409, 'Study sampling must be frozen before any assignment is created.')
    try:
        study = create_study(db, experiment, body.sample_size, body.seed, body.rubric_version)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    audit(db, user, 'Human study frozen', f'{experiment.name}: {len(study.case_ids)} sampled cases')
    db.commit()
    return serialize(study)


@app.get('/api/review/mine')
def own_reviews(user=Depends(current_user), db=Depends(database)):
    ratings = db.scalars(select(Rating).join(Experiment, Experiment.id == Rating.experiment_id).where(Experiment.project_id == user.project_id, Rating.reviewer_id == user.id, Rating.submitted == True)).all()
    return {'ratings': [{**{k: v for k, v in vars(r).items() if k != 'presentation'}, **blind_case(db, db.get(Experiment, r.experiment_id), r)} for r in effective_ratings(db, ratings)]}


def blind_case(db, experiment, rating):
    case = next(c for c in materialized_cases(db, experiment) if c['id'] == rating.case_id)
    study = db.scalar(select(HumanStudy).where(HumanStudy.experiment_id == experiment.id))
    image = experiment.manifest['dataset'].get('task') == 'text-to-image'
    return {'assignment_id': rating.id, 'case_id': case['id'], 'input': case['input'], 'reference': case['reference'], 'A': case.get(rating.presentation[0]) or '', 'B': case.get(rating.presentation[1]) or '', 'rubric': study.rubric, 'image_urls': {letter: f'/api/review/images/{rating.id}/{letter}' for letter in ['A', 'B']} if image else None}


@app.get('/api/review/images/{rating_id}/{letter}')
def blind_image(rating_id: str, letter: Literal['A', 'B'], user=Depends(current_user), db=Depends(database)):
    rating = db.get(Rating, rating_id)
    if not rating or rating.reviewer_id != user.id:
        raise HTTPException(404, 'Assignment not found.')
    experiment = scoped(db, Experiment, rating.experiment_id, user)
    case = next(c for c in materialized_cases(db, experiment) if c['id'] == rating.case_id)
    from backend.image_evaluation import read_image
    frozen = experiment.results.get('artifacts', experiment.manifest.get('artifacts', {}))
    try:
        image = read_image(db, case[f'{rating.presentation[0 if letter == "A" else 1]}_artifact'], frozen, user.project_id)
    except (KeyError, ValueError, FileNotFoundError) as exc:
        raise HTTPException(409, 'Frozen image evidence is unavailable.') from exc
    content = io.BytesIO()
    image.save(content, format='PNG')
    return Response(content.getvalue(), media_type='image/png')


@app.post('/api/review/corrections')
def correct_rating(body: CorrectionInput, user=Depends(current_user), db=Depends(database)):
    rating = db.get(Rating, body.rating_id)
    if not rating or rating.reviewer_id != user.id:
        raise HTTPException(404, 'Rating not found.')
    lock_evidence(db, scoped(db, Experiment, rating.experiment_id, user))
    db.refresh(rating)
    if not rating.submitted:
        raise HTTPException(409, 'Only submitted judgments can receive a recorded correction.')
    current = db.scalar(select(__import__('sqlalchemy').func.max(RatingCorrection.revision)).where(RatingCorrection.rating_id == rating.id)) or 0
    if current != body.expected_revision:
        raise HTTPException(409, 'This judgment has a newer correction. Refresh before correcting it.')
    correction = RatingCorrection(id=uid(), rating_id=rating.id, revision=current + 1, choice=body.choice, scores=body.scores, note=body.note, reason=body.reason)
    db.add(correction)
    audit(db, user, 'Rating correction recorded', f'{rating.case_id}: revision {current + 1}; original retained')
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'A concurrent correction was already recorded.') from exc
    return serialize(correction)


@app.get('/api/experiments/{experiment_id}/adjudication')
def adjudication_inbox(experiment_id: str, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    ratings, _ = evidence(db, experiment)
    return {'cases': adjudication_status(db, experiment.id, effective_ratings(db, ratings))}


@app.post('/api/experiments/{experiment_id}/adjudication')
def adjudicate(experiment_id: str, body: AdjudicationInput, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    lock_evidence(db, experiment)
    ratings, _ = evidence(db, experiment)
    current = next((item for item in adjudication_status(db, experiment.id, effective_ratings(db, ratings)) if item['case_id'] == body.case_id), None)
    if not current or current['evidence_checksum'] != body.evidence_checksum:
        raise HTTPException(409, 'Disagreement evidence changed or no longer needs adjudication. Refresh it.')
    if user.id in current['reviewer_ids']:
        raise HTTPException(403, 'Adjudication requires an independent owner who did not rate this case.')
    item = Adjudication(id=uid(), experiment_id=experiment.id, adjudicator_id=user.id, **body.model_dump())
    db.add(item)
    audit(db, user, 'Independent adjudication recorded', f'{body.case_id}: {body.choice}; {body.reason}')
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'This evidence version already has an adjudication.') from exc
    return serialize(item)


@app.post('/api/experiments/{experiment_id}/exceptions')
def approve_exception(experiment_id: str, body: ExceptionInput, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    lock_evidence(db, experiment)
    waivable = body.check_name in ['Practical improvement', 'Uncertainty floor'] or body.check_name.startswith('Protected slice: ')
    if not waivable:
        raise HTTPException(422, 'Missing evidence, sample/reviewer coverage, safety vetoes, and unresolved adjudication cannot be waived.')
    current = governed_decision(db, experiment)
    if not any(check['name'] == body.check_name and check['status'] == 'FAIL' for check in current['checks']):
        raise HTTPException(422, 'Only an actual failed quality-policy check can receive an exception.')
    item = GateException(id=uid(), experiment_id=experiment.id, approver_id=user.id, policy_checksum=digest(experiment.manifest['gates']), **body.model_dump())
    db.add(item)
    audit(db, user, 'Quality exception approved', f'{body.check_name}: {body.reason}')
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, 'An exception already exists for this frozen policy/check.') from exc
    return serialize(item)


@app.get('/api/reports/{report_id}/html', response_class=HTMLResponse)
def report_html(report_id: str, user=Depends(owner), db=Depends(database)):
    report = scoped(db, Report, report_id, user)
    s = report.snapshot
    esc = lambda value: html.escape(str(value))
    rows = ''.join(f'<tr><td>{esc(m["name"])}</td><td>{esc(m.get("baseline", "Unavailable"))}</td><td>{esc(m.get("candidate", "Unavailable"))}</td><td>{esc(m.get("delta", "—"))}</td><td>{esc(m.get("ci", "—"))}</td></tr>' for m in s['results']['metrics'].values())
    checks = ''.join(f'<li><strong>{esc(c["status"])} · {esc(c["name"])}</strong> — {esc(c["detail"])}</li>' for c in s['decision']['checks'])
    cases = ''.join(f'<details open id="{esc(c["id"])}"><summary>{esc(c["id"])}</summary><p><b>Input:</b> {esc(c["input"])}</p><p><b>Reference:</b> {esc(c["reference"])}</p><p><b>Baseline:</b> {esc(c.get("baseline") or c.get("baseline_artifact", ""))}</p><p><b>Candidate:</b> {esc(c.get("candidate") or c.get("candidate_artifact", ""))}</p></details>' for c in s.get('case_evidence', s['manifest']['cases']))
    limits = ''.join(f'<li>{esc(x)}</li>' for x in s['decision']['limitations'])
    synthetic = '<p class="notice">Synthetic demonstration data — not a real model benchmark.</p>' if s['manifest']['dataset'].get('synthetic') else ''
    failure_list = ''.join(f'<li><a href="#{esc(f["case_id"])}">{esc(f["case_id"])}</a> · {esc(f["severity"])} / {esc(f["category"])} · {esc(f["evidence"])} ({"resolved" if f["resolved"] else "unresolved"})</li>' for f in s['failures'])
    from backend.report_content import sections
    full_evidence = ''.join(f'<h2>{esc(title)}</h2><pre>{esc(json.dumps(value, ensure_ascii=False, indent=2))}</pre>' for title, value in sections(s))
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(s['name'])} · TOPPER</title><style>body{{font:16px/1.65 system-ui;color:#162c31;max-width:1000px;margin:48px auto;padding:0 24px}}h1{{font-size:36px}}h2{{margin-top:40px}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;border-bottom:1px solid #cad4d5;padding:12px}}code,pre{{overflow-wrap:anywhere;white-space:pre-wrap;word-break:break-word}}.notice{{background:#f9edcf;padding:16px}}details{{border-bottom:1px solid #cad4d5;padding:16px 0}}@media print{{body{{margin:0}}details{{break-inside:avoid}}}}</style></head><body><h1>TOPPER / {esc(s['name'])}</h1>{synthetic}<p>Published {esc(s['published_at'])} by {esc(s['published_by'])}</p><h2>Release decision: {esc(s['decision']['verdict'])}</h2><ul>{checks}</ul><h2>Measured comparison</h2><table><thead><tr><th>Metric</th><th>Baseline</th><th>Candidate</th><th>Delta</th><th>95% paired CI</th></tr></thead><tbody>{rows}</tbody></table><p>Uncertainty methods, directions and sample counts are recorded below for each metric. Positive improvement delta always favors the candidate; FID is lower-is-better.</p><h2>Limitations</h2><ul>{limits}</ul><h2>Human review</h2><pre>{esc(json.dumps(s['human'], indent=2))}</pre><h2>Failure ledger</h2><ul>{failure_list or '<li>No recorded failures. This is not proof of safety.</li>'}</ul><h2>Case evidence</h2>{cases}<h2>Reproducibility passport</h2><p>Snapshot checksum: <code>{esc(report.checksum)}</code></p><p>Manifest checksum: <code>{esc(s['manifest']['checksum'])}</code></p><pre>{esc(json.dumps(s['results']['environment'], indent=2))}</pre>{full_evidence}</body></html>'''


@app.post('/api/members')
def add_member(body: MemberInput, user=Depends(owner), db=Depends(database)):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, 'This email already has an account.')
    member = User(id=uid(), email=body.email.lower(), name=body.name, password=password_hash(body.password), role=body.role, project_id=user.project_id)
    db.add(member)
    db.flush()
    db.add(Membership(project_id=user.project_id, user_id=member.id, role=body.role))
    audit(db, user, 'Member added', f'{body.name} ({body.role})')
    db.commit()
    return serialize(member, ('password',))


@app.get('/api/experiments/{experiment_id}/evidence-records')
def evidence_records(experiment_id: str, page: int = 1, page_size: int = 50, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    if page < 1 or not 1 <= page_size <= 200:
        raise HTTPException(422, 'Use page >= 1 and page_size between 1 and 200.')
    offset = (page - 1) * page_size
    records = db.scalars(select(MetricRecord).where(MetricRecord.experiment_id == experiment.id).order_by(MetricRecord.scope_case, MetricRecord.metric, MetricRecord.side).offset(offset).limit(page_size)).all()
    total = db.scalar(select(__import__('sqlalchemy').func.count()).select_from(MetricRecord).where(MetricRecord.experiment_id == experiment.id))
    return {'experiment_id': experiment.id, 'page': page, 'page_size': page_size, 'total': total, 'records': [serialize(record) for record in records], 'manifest_checksum': experiment.manifest['checksum']}


@app.get('/api/experiments/{experiment_id}/generations')
def generation_records(experiment_id: str, page: int = 1, page_size: int = 50, user=Depends(owner), db=Depends(database)):
    experiment = scoped(db, Experiment, experiment_id, user)
    if page < 1 or not 1 <= page_size <= 200:
        raise HTTPException(422, 'Use page >= 1 and page_size between 1 and 200.')
    query = select(Generation, DatasetCase.external_id).join(DatasetCase, Generation.case_id == DatasetCase.id).where(Generation.experiment_id == experiment.id).order_by(DatasetCase.position, Generation.side)
    rows = db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
    total = db.scalar(select(__import__('sqlalchemy').func.count()).select_from(Generation).where(Generation.experiment_id == experiment.id))
    return {'page': page, 'page_size': page_size, 'total': total, 'records': [{**serialize(row), 'case_id': external_id} for row, external_id in rows]}


@app.get('/api/artifacts')
def list_artifacts(experiment_id: str | None = None, user=Depends(owner), db=Depends(database)):
    query = select(Artifact).where(Artifact.project_id == user.project_id)
    if experiment_id:
        scoped(db, Experiment, experiment_id, user)
        query = query.where(Artifact.experiment_id == experiment_id)
    items = db.scalars(query.order_by(Artifact.created_at.desc()).limit(200)).all()
    return {'artifacts': [serialize(item, ('storage_key',)) for item in items], 'limit': 200}


@app.post('/api/artifacts')
async def upload_artifact(file: UploadFile = File(...), experiment_id: str | None = Form(None), purpose: Literal['evidence', 'dataset', 'output', 'reference-image', 'generated-image'] = Form('evidence'), user=Depends(owner), db=Depends(database)):
    if experiment_id:
        scoped(db, Experiment, experiment_id, user)
    try:
        attributes = validate_upload(file.file, file.filename)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if purpose in ['reference-image', 'generated-image'] and not attributes['media_type'].startswith('image/'):
        raise HTTPException(422, 'Image collections require actual PNG, JPEG, or WebP artifacts.')
    attributes['metadata_json'] = {**attributes['metadata_json'], 'purpose': purpose, 'storage_backend': app.state.artifact_store.kind, 'role': 'supplemental evidence; not a scored/frozen input'}
    artifact = Artifact(id=uid(), project_id=user.project_id, owner_id=user.id, experiment_id=experiment_id, filename=file.filename, storage_key=f'{hashlib.sha256(user.project_id.encode()).hexdigest()}/{secrets.token_hex(16)}', **attributes)
    store = app.state.artifact_store
    try:
        store.put(artifact.storage_key, file.file, attributes)
    except Exception as exc:
        raise HTTPException(503, 'Artifact storage is unavailable. No metadata was committed; retry later.') from exc
    try:
        db.add(artifact)
        audit(db, user, 'Artifact uploaded', f'{artifact.filename} · {artifact.size_bytes} bytes · {artifact.sha256}')
        db.commit()
    except Exception:
        db.rollback()
        store.remove_failed_upload(artifact.storage_key)
        raise
    return serialize(artifact, ('storage_key',))


@app.post('/api/artifacts/{artifact_id}/access')
def artifact_access(artifact_id: str, user=Depends(owner), db=Depends(database)):
    artifact = scoped(db, Artifact, artifact_id, user)
    token, expires = issue_ticket(app.state.artifact_signing_key, artifact, user.id)
    return {'url': f'/api/artifacts/{artifact.id}/download?token={token}', 'expires_at': expires, 'sha256': artifact.sha256, 'requires_session': True}


@app.get('/api/artifacts/{artifact_id}/download')
def artifact_download(artifact_id: str, token: str = '', user=Depends(owner), db=Depends(database)):
    artifact = scoped(db, Artifact, artifact_id, user)
    try:
        verify_ticket(app.state.artifact_signing_key, token, artifact, user.id)
    except ValueError as exc:
        raise HTTPException(403, str(exc)) from exc
    if artifact.metadata_json.get('storage_backend') != app.state.artifact_store.kind:
        raise HTTPException(503, 'This artifact belongs to a different storage backend. Restore the original configuration or migrate its object before downloading.')
    try:
        content = verified_download(app.state.artifact_store, artifact)
    except FileNotFoundError as exc:
        raise HTTPException(404, 'Artifact object is missing. Restore it from backup.') from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(503, 'Artifact storage is unavailable.') from exc

    def stream():
        try:
            yield from iter(lambda: content.read(65536), b'')
        finally:
            content.close()
    return StreamingResponse(stream(), media_type=artifact.media_type, headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(artifact.filename)}", 'Content-Length': str(artifact.size_bytes), 'X-Artifact-SHA256': artifact.sha256})
