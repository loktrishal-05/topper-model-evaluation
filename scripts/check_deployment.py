"""Exercise a running deployment over HTTP using clearly labeled synthetic evidence."""
import argparse
import json
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.verify_report import verify_report


def verify_deployment(url, env_file, destination):
    settings = dotenv_values(env_file)
    destination.mkdir(parents=True, exist_ok=False)
    token = uuid4().hex[:12]
    with httpx.Client(base_url=url.rstrip('/') + '/api', timeout=60) as client:
        def post(path, body):
            response = client.post(path, json=body)
            response.raise_for_status()
            return response.json()

        assert client.get('/ready').status_code == 200
        post('/auth/login', {'email': settings['BOOTSTRAP_EMAIL'], 'password': settings['BOOTSTRAP_PASSWORD']})
        project = post('/projects', {'name': f'Synthetic deployment verification {token}'})
        post(f'/projects/{project["id"]}/select', {})
        models = [post('/models', {'name': f'Synthetic imported {side}', 'revision': 'fixture-v1', 'config': {'source': 'synthetic infrastructure check'}}) for side in ['baseline', 'candidate']]
        cases = [{'id': f'case-{index}', 'input': f'Synthetic infrastructure source {index}.', 'reference': 'The red fox jumps over the fence.', 'baseline': 'A fox jumps.', 'candidate': 'The red fox jumps over the fence.', 'tags': ['fixture']} for index in range(2)]
        dataset = post('/datasets', {'name': 'Synthetic HTTP fixture', 'synthetic': True, 'cases': cases})
        item = post('/experiments', {'name': 'Synthetic deployed evaluation', 'dataset_id': dataset['id'], 'baseline_id': models[0]['id'], 'candidate_id': models[1]['id'], 'metrics': ['bleu', 'rougeL'], 'gates': {'min_cases': 2, 'min_reviewers': 0, 'min_review_cases': 0}})
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            item = client.get(f'/experiments/{item["id"]}').json()
            if item['status'] in ['complete', 'failed', 'cancelled']:
                break
            time.sleep(.5)
        assert item['status'] == 'complete', item['job']
        assert item['results']['metrics']['bleu']['candidate'] > 99.99
        post(f'/experiments/{item["id"]}/study', {'sample_size': 2})
        email, password = f'fixture-{token}@example.test', uuid4().hex + uuid4().hex
        post('/members', {'email': email, 'password': password, 'name': 'Synthetic automated reviewer'})
        with httpx.Client(base_url=url.rstrip('/') + '/api', timeout=60) as reviewer:
            assert reviewer.post('/auth/login', json={'email': email, 'password': password}).status_code == 200
            assert reviewer.get('/system').status_code == 403
            task = reviewer.post(f'/review/{item["id"]}/case-0', json={}).json()
            assert 'baseline' not in task and 'candidate' not in task
            body = {'assignment_id': task['assignment_id'], 'choice': 'cannot_determine', 'scores': {f'{side}_{criterion}': 3 for side in ['A', 'B'] for criterion in ['faithfulness', 'clarity']}, 'note': 'Synthetic automation checks persistence only; not human quality evidence.'}
            assert reviewer.post('/review/submit', json=body).status_code == 200
            assert reviewer.post('/review/submit', json=body).status_code == 409
        artifact = client.post('/artifacts', data={'experiment_id': item['id']}, files={'file': ('synthetic-fixture.txt', b'Synthetic deployment evidence fixture', 'text/plain')})
        artifact.raise_for_status()
        access = post(f'/artifacts/{artifact.json()["id"]}/access', {})
        downloaded = client.get(url.rstrip('/') + access['url'])
        assert downloaded.content == b'Synthetic deployment evidence fixture'
        report = post(f'/experiments/{item["id"]}/publish', {})
        response = client.get(f'/reports/{report["id"]}')
        integrity = verify_report(response.json())
        (destination / 'report.json').write_bytes(response.content)
        for extension in ['html', 'pdf']:
            response = client.get(f'/reports/{report["id"]}/{extension}')
            response.raise_for_status()
            (destination / f'report.{extension}').write_bytes(response.content)
        assert (destination / 'report.pdf').read_bytes().startswith(b'%PDF')
        runtime = client.get('/system').json()
        evidence = {'url': url, 'project_id': project['id'], 'experiment_id': item['id'], 'worker': runtime['worker_backend'], 'dependencies': runtime['dependencies'], 'report_integrity': integrity, 'checks': ['HTTP authentication', 'project isolation', 'dataset/model registration', 'queued corpus evaluation', 'explicit study setup', 'blinded immutable synthetic judgment', 'private artifact checksum download', 'HTML/PDF/JSON exports']}
        (destination / 'verification.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
        return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True)
    parser.add_argument('--env-file', type=Path, required=True, help='Private bootstrap credentials; never printed')
    parser.add_argument('--output', type=Path, default=Path('data/verification') / f'deployment-{uuid4().hex[:10]}')
    args = parser.parse_args()
    verify_deployment(args.url, args.env_file, args.output)
    print(f'Live deployment workflow passed. Synthetic evidence: {args.output / "verification.json"}')
