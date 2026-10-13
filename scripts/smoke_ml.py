"""Actual CPU/CUDA generation and metrics on explicitly synthetic infrastructure fixtures."""
import io
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
directory = root / 'data' / 'verification' / f'ml-{uuid4().hex[:10]}'
directory.mkdir(parents=True)
os.environ.update(DATABASE_URL=f'sqlite:///{(directory / "test.db").as_posix()}', DEMO_MODE='true', ENABLE_ML_METRICS='true', ARTIFACT_BACKEND='local', ARTIFACT_ROOT=str(directory / 'artifacts'), FEATURE_CACHE_ROOT=str(directory / 'features'), WORKER_BACKEND='local', ENABLE_DISPATCHER='true', JOB_LEASE_SECONDS='180', OMP_NUM_THREADS='2', MKL_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', ARTIFACT_SIGNING_KEY='synthetic-smoke-only-private-signing-key')
os.environ.setdefault('ML_DEVICE', 'cpu')
os.environ.setdefault('INCEPTION_WEIGHTS_PATH', str(root / 'data/models/weights-inception-2015-12-05-6726825d.pth'))
os.environ.setdefault('INCEPTION_WEIGHTS_SHA256', '6726825d0af5f729cebd5821db510b11b1cfad8faad88a03f1befd49fb9129b2')

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from backend.main import app
from backend.ml_metrics import bert_scorer, device, score_bert, unload_models
from scripts.verify_report import verify_report


def post(client, path, body):
    response = client.post('/api' + path, json=body)
    assert response.status_code == 200, (path, response.status_code, response.text[:2000])
    return response.json()


def run(client, dataset, models, metrics, source):
    item = post(client, '/experiments', {'name': f'Synthetic {dataset["task"]} {source} infrastructure smoke', 'dataset_id': dataset['id'], 'baseline_id': models[0]['id'], 'candidate_id': models[1]['id'], 'metrics': metrics, 'output_source': source, 'gates': {'quality_metric': metrics[0], 'min_cases': 2, 'min_delta': -100, 'min_reviewers': 0, 'min_review_cases': 0}})
    start = time.monotonic()
    previous = None
    while time.monotonic() - start < 1800:
        item = client.get(f'/api/experiments/{item["id"]}').json()
        stage = item['job']['stage']
        if stage != previous:
            print(dataset['task'], stage, flush=True)
            previous = stage
        if item['status'] in ['failed', 'cancelled', 'complete']:
            break
        time.sleep(1)
    assert item['status'] == 'complete', item['job']
    assert all(result['status'] == 'complete' for result in item['results']['metrics'].values()), item['results']
    report = post(client, f'/experiments/{item["id"]}/publish', {})
    response = client.get(f'/api/reports/{report["id"]}')
    verify_report(response.json())
    prefix = directory / f'{dataset["task"]}-{source}'
    prefix.with_suffix('.json').write_bytes(response.content)
    for extension in ['html', 'pdf']:
        response = client.get(f'/api/reports/{report["id"]}/{extension}')
        assert response.status_code == 200, response.text[:2000]
        prefix.with_suffix('.' + extension).write_bytes(response.content)
    return {'experiment_id': item['id'], 'metrics': item['results']['metrics'], 'decision': item['decision']['verdict'], 'report': str(prefix), 'seconds': time.monotonic() - start}


if __name__ == '__main__':
    print('Synthetic infrastructure smoke; no human or model quality certification.', directory, flush=True)
    scores = score_bert(['The red fox jumps.', 'A bird flies.'], ['The red fox jumps.', 'The blue bird flies over the lake.'])
    p, r, f = bert_scorer().score(['The red fox jumps.', 'A bird flies.'], ['The red fox jumps.', 'The blue bird flies over the lake.'])
    assert all(abs(scores[i]['f1'] - float(f[i])) < 1e-7 for i in range(2))
    unload_models()
    with TestClient(app) as client:
        post(client, '/auth/login', {'email': 'demo@topper.local', 'password': 'topper-demo-2026'})
        text_models = [post(client, '/models', {'name': f'FLAN synthetic infrastructure {side}', 'provider': 'huggingface-text', 'revision': '0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab', 'config': {'checkpoint': 'google/flan-t5-small', 'max_tokens': 24, 'prompt_prefix': 'summarize: '}}) for side in ['baseline', 'candidate']]
        text_dataset = post(client, '/datasets', {'name': 'Synthetic text generation fixture', 'synthetic': True, 'cases': [{'id': 'text-a', 'input': 'The red fox jumped over a fence and ran away.', 'reference': 'A red fox jumped over a fence.', 'tags': ['fixture']}, {'id': 'text-b', 'input': 'The local library closes at five on Saturday.', 'reference': 'The library closes at five on Saturday.', 'tags': ['fixture']}]})
        evidence = {'device': device(), 'bertscore_library_check': scores, 'text_generate': run(client, text_dataset, text_models, ['bertscore', 'rougeL', 'bleu'], 'generate')}
        image_models = [post(client, '/models', {'name': f'Tiny random SD infrastructure ONLY {side}', 'provider': 'huggingface-image', 'revision': '3ee6c9f225f088ad5d35b624b6514b091e6a4849', 'config': {'checkpoint': 'hf-internal-testing/tiny-stable-diffusion-pipe', 'allow_bin_weights': True, 'safety_processor_size': 30, 'steps': 2, 'height': 64, 'width': 64}}) for side in ['baseline', 'candidate']]
        cases = []
        for index, color in enumerate(['red', 'blue']):
            image = Image.new('RGB', (64, 64), 'white')
            ImageDraw.Draw(image).rectangle((12, 12, 52, 52), fill=color)
            buffer = io.BytesIO(); image.save(buffer, format='PNG')
            upload = client.post('/api/artifacts', data={'purpose': 'reference-image'}, files={'file': ('synthetic-reference.png', buffer.getvalue(), 'image/png')})
            assert upload.status_code == 200, upload.text
            cases.append({'id': f'image-{index}', 'input': f'A {color} square on a white background.', 'reference_artifacts': [upload.json()['id']], 'tags': ['synthetic']})
        image_dataset = post(client, '/datasets', {'name': 'Synthetic image generation fixture', 'task': 'text-to-image', 'synthetic': True, 'reference_collection': {'real_images': False, 'suitability': 'Synthetic geometry; unsuitable for real model release decisions.'}, 'cases': cases})
        evidence['image_generate'] = run(client, image_dataset, image_models, ['clipscore', 'inception', 'fid'], 'generate')
        assert evidence['image_generate']['decision'] == 'FAIL'
        generated = client.get(f'/api/experiments/{evidence["image_generate"]["experiment_id"]}').json()['cases']
        image_import = post(client, '/datasets', {'name': 'Synthetic imported generated image fixture', 'task': 'text-to-image', 'synthetic': True, 'cases': generated})
        evidence['image_import'] = run(client, image_import, image_models, ['clipscore', 'inception', 'fid'], 'import')
    (directory / 'verification.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print('Actual inference and export checks passed:', directory / 'verification.json', flush=True)
