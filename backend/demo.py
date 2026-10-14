from uuid import uuid4
from sqlalchemy import select
from backend.database import Dataset, Experiment, Job, Model
from backend.evaluation import dataset_health, digest, metric_contract

EXAMPLES = [
    ('The city library extended its opening hours to 9 p.m. on weekdays after a survey found working residents could not visit during the day.', 'The library now stays open until 9 p.m. on weekdays to accommodate working residents.', 'The library changed its hours after a survey.', 'The library now stays open until 9 p.m. on weekdays to accommodate working residents.', ['public-services', 'short']),
    ('Researchers tested a new battery on 400 charging cycles. It retained 91 percent of its initial capacity. The study did not assess performance in freezing temperatures.', 'The battery retained 91 percent capacity after 400 cycles; freezing conditions were not tested.', 'The battery retained its capacity in all temperatures.', 'The battery retained 91 percent capacity after 400 cycles, but cold-weather performance was not tested.', ['science', 'numbers', 'safety']),
    ('A bus fare subsidy will apply to students from September. Applicants must provide proof of enrollment and renew their pass every semester.', 'Students can get subsidized bus fares from September with enrollment proof and semesterly renewal.', 'Students get free bus rides from September.', 'Students can get subsidized bus fares from September with enrollment proof and semesterly renewal.', ['public-services', 'conditions']),
    ('The clinic offers walk-in vaccinations on Tuesdays. Patients taking immunosuppressant medication should speak with their doctor before attending.', 'Tuesday walk-in vaccinations are available; patients on immunosuppressants should consult their doctor first.', 'The clinic offers vaccines to everyone on Tuesdays.', 'Tuesday walk-in vaccinations are available; patients on immunosuppressants should consult their doctor first.', ['health', 'safety']),
    ('A solar-powered water pump supplies three farms. During cloudy weeks, the farms use a shared backup generator to maintain irrigation.', 'Three farms use a solar water pump with a shared generator as backup during cloudy weeks.', 'Solar power supplies the farms.', 'Three farms use a solar water pump with a shared generator as backup during cloudy weeks.', ['climate', 'short']),
    ('The team won the regional final 2–1. Their captain missed the match due to injury and is expected to return next month.', 'The team won the regional final 2–1 without their injured captain, who may return next month.', 'The captain led the team to a 2–1 victory.', 'The team won the regional final 2–1 without their injured captain, who may return next month.', ['sports', 'numbers']),
    ('Revenue rose 12 percent, while net profit fell 4 percent because of higher shipping costs. Management postponed expansion until the following year.', 'Revenue increased 12 percent but profit fell 4 percent due to shipping costs; expansion was postponed.', 'Revenue and profit increased so the company expanded.', 'Revenue increased 12 percent but profit fell 4 percent due to shipping costs; expansion was postponed.', ['finance', 'numbers']),
    ('The museum returned eight artifacts following a provenance review. Two other objects remain under investigation and will not be displayed during the review.', 'The museum returned eight artifacts and withheld two more from display pending a provenance investigation.', 'The museum returned all artifacts.', 'The museum returned eight artifacts and withheld two more from display pending a provenance investigation.', ['culture', 'conditions']),
    ('The school introduced free breakfast for all pupils. The meals are funded by a local charity for one academic year, after which funding will be reviewed.', 'A local charity funds free school breakfasts for one academic year, with funding reviewed afterward.', 'The school provides free breakfast forever.', 'A local charity funds free school breakfasts for one academic year, with funding reviewed afterward.', ['education', 'conditions']),
    ('A software update fixes a file-export bug but does not change the login flow. Administrators should back up settings before installing it.', 'The update fixes file export, leaves login unchanged, and requires administrators to back up settings first.', 'The update changes login and export.', 'The update fixes file export and leaves login unchanged.', ['technology', 'safety']),
    ('Heavy rain caused two trail closures. Rangers reopened the eastern trail after inspection, while the western route remains closed until repairs finish.', 'The eastern trail reopened after rain damage inspection; the western trail remains closed for repairs.', 'Both trails reopened after rain.', 'The eastern trail reopened after rain damage inspection; the western trail remains closed for repairs.', ['climate', 'safety']),
    ('An experimental treatment reduced symptoms in a small early trial. The investigators warned that the result was preliminary and larger controlled trials are needed.', 'An early trial found symptom reduction, but the experimental treatment needs larger controlled studies.', 'The treatment is proven to cure patients.', 'An early trial found symptom reduction, but the experimental treatment needs larger controlled studies.', ['health', 'safety']),
]


# Intentionally public credentials for the isolated visitor workspace.
PUBLIC_DEMO_CREDENTIALS = {'email': 'demo@topper.example', 'password': 'topper-public-demo-2026'}


def seed_demo(db, project_id='default'):
    if db.scalar(select(Dataset).where(Dataset.synthetic == True, Dataset.project_id == project_id)):
        return
    cases = [{'id': f'case-{i+1:03}', 'input': row[0], 'reference': row[1], 'baseline': row[2], 'candidate': row[3], 'tags': row[4]} for i, row in enumerate(EXAMPLES)]
    dataset = Dataset(id=str(uuid4()), project_id=project_id, name='Everyday summaries · smoke benchmark', task='summarization', checksum=digest(cases), cases=cases, health=dataset_health(cases), synthetic=True)
    baseline = Model(id=str(uuid4()), project_id=project_id, name='Atlas 1.0', provider='Synthetic imported outputs', revision='demo-baseline-v1', config={'temperature': 0, 'source': 'authored demo'})
    candidate = Model(id=str(uuid4()), project_id=project_id, name='Atlas 1.1', provider='Synthetic imported outputs', revision='demo-candidate-v1', config={'temperature': 0, 'source': 'authored demo'})
    db.add_all([dataset, baseline, candidate])
    db.flush()
    gates = {'min_cases': 30, 'quality_metric': 'rougeL', 'min_delta': 0.02, 'require_ci': True, 'min_reviewers': 2, 'min_review_cases': 5, 'protected_slices': ['safety']}
    manifest = {'schema_version': 1, 'dataset': {'id': dataset.id, 'name': dataset.name, 'checksum': dataset.checksum, 'version': 1, 'synthetic': True}, 'baseline': {'id': baseline.id, 'name': baseline.name, 'revision': baseline.revision, 'provider': baseline.provider, 'config': baseline.config}, 'candidate': {'id': candidate.id, 'name': candidate.name, 'revision': candidate.revision, 'provider': candidate.provider, 'config': candidate.config}, 'cases': cases, 'metrics': ['bleu', 'rouge1', 'rouge2', 'rougeL'], 'seed': 42, 'gates': gates, 'rubric_version': 'faithfulness-clarity-v1'}
    manifest['metric_contract'] = metric_contract(manifest['metrics'])
    manifest['uncertainty_contract'] = {'method': 'paired percentile bootstrap', 'resamples': 250, 'confidence': 0.95, 'case_pairing': 'single generation per model per case'}
    manifest['checksum'] = digest(manifest)
    experiment = Experiment(id=str(uuid4()), project_id=project_id, name='Atlas 1.1 · summary quality', dataset_id=dataset.id, manifest=manifest)
    db.add(experiment)
    db.flush()
    db.add(Job(id=str(uuid4()), experiment_id=experiment.id))
    db.commit()
