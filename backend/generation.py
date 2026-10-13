"""Local Hugging Face text and diffusion adapters with pinned model revisions."""
import re
import math
from functools import lru_cache
from backend.ml_metrics import device


def generation_contract(image=False):
    from importlib.metadata import PackageNotFoundError, version
    packages = ['torch', 'transformers', 'safetensors'] + (['diffusers', 'accelerate'] if image else [])
    versions = {}
    for package in packages:
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            raise ValueError(f'Install backend/requirements-ml.txt and torch before generation ({package} is missing).') from None
    return {'adapter': 'diffusion-v1' if image else 'seq2seq-v1', 'packages': versions, 'device': device(), 'trust_remote_code': False, 'reproducibility': 'Pinned inputs; hardware-independent generation is not guaranteed.'}


def validate_model(model):
    checkpoint = model.config.get('checkpoint')
    if not isinstance(checkpoint, str) or not checkpoint or not re.fullmatch(r'[a-f0-9]{40}', model.revision):
        raise ValueError('Live adapters require config.checkpoint and an immutable 40-character model revision.')
    if model.provider not in ['huggingface-text', 'huggingface-image']:
        raise ValueError('Choose a registered huggingface-text or huggingface-image adapter.')
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', checkpoint):
        raise ValueError('Use a Hugging Face organization/model ID, not a local path or URL.')
    limits = {'max_tokens': (1, 512), 'max_input_tokens': (1, 512), 'steps': (1, 100), 'height': (64, 512), 'width': (64, 512), 'safety_processor_size': (16, 336)}
    for name, (low, high) in limits.items():
        if name in model.config and (type(model.config[name]) is not int or not low <= model.config[name] <= high):
            raise ValueError(f'{name} must be an integer from {low} to {high}.')
    for name in ['width', 'height']:
        if name in model.config and model.config[name] % 8:
            raise ValueError('Image dimensions must be multiples of eight.')
    for name, maximum in [('temperature', 5), ('guidance_scale', 30)]:
        value = model.config.get(name, 0)
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= maximum:
            raise ValueError(f'{name} must be finite and between 0 and {maximum}.')
    if 'allow_bin_weights' in model.config and type(model.config['allow_bin_weights']) is not bool:
        raise ValueError('allow_bin_weights must be a JSON boolean.')
    return checkpoint


@lru_cache(maxsize=1)
def text_model(checkpoint, revision):
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, revision=revision, trust_remote_code=False)
    model = AutoModelForSeq2SeqLM.from_pretrained(checkpoint, revision=revision, trust_remote_code=False, use_safetensors=True).to(device()).eval()
    return model, tokenizer


def generate_text(model_version, prompt, seed):
    import torch
    from transformers import set_seed
    checkpoint = validate_model(model_version)
    if model_version.provider != 'huggingface-text':
        raise ValueError('Text generation requires a text adapter.')
    model, tokenizer = text_model(checkpoint, model_version.revision)
    set_seed(seed)
    prefix = str(model_version.config.get('prompt_prefix', 'summarize: '))
    tokens = tokenizer(prefix + prompt, return_tensors='pt', truncation=True, max_length=int(model_version.config.get('max_input_tokens', 512))).to(device())
    temperature = float(model_version.config.get('temperature', 0))
    with torch.inference_mode():
        output = model.generate(**tokens, max_new_tokens=min(512, int(model_version.config.get('max_tokens', 128))), do_sample=temperature > 0, **({'temperature': temperature} if temperature > 0 else {}))
    return tokenizer.decode(output[0], skip_special_tokens=True)


@lru_cache(maxsize=1)
def image_model(checkpoint, revision, allow_bin=False, safety_processor_size=None):
    import torch
    import os
    from diffusers import DiffusionPipeline
    if tuple(int(v) for v in torch.__version__.split('+')[0].split('.')[:2]) < (2, 6):
        raise RuntimeError('Generation requires torch >= 2.6 weights-only loading.')
    os.environ['TORCH_FORCE_WEIGHTS_ONLY_LOAD'] = '1'
    pipeline = DiffusionPipeline.from_pretrained(checkpoint, revision=revision, torch_dtype=torch.float16 if device().startswith('cuda') else torch.float32, use_safetensors=not allow_bin, custom_pipeline=None)
    if safety_processor_size is not None:
        if not pipeline.safety_checker or pipeline.safety_checker.config.vision_config.image_size != safety_processor_size:
            raise ValueError('Safety preprocessing size must match the pinned safety encoder.')
        pipeline.feature_extractor.size = {'shortest_edge': safety_processor_size}
        pipeline.feature_extractor.crop_size = {'height': safety_processor_size, 'width': safety_processor_size}
    if device().startswith('cuda'):
        pipeline.enable_model_cpu_offload()
    else:
        pipeline.to(device())
    pipeline.enable_attention_slicing()
    return pipeline


def generate_image(model_version, prompt, seed):
    import torch
    checkpoint = validate_model(model_version)
    if model_version.provider != 'huggingface-image':
        raise ValueError('Image generation requires an image adapter.')
    pipeline = image_model(checkpoint, model_version.revision, bool(model_version.config.get('allow_bin_weights', False)), model_version.config.get('safety_processor_size'))
    generator = torch.Generator(device=device()).manual_seed(seed)
    result = pipeline(prompt=prompt, generator=generator, num_inference_steps=min(100, int(model_version.config.get('steps', 20))), guidance_scale=float(model_version.config.get('guidance_scale', 7.5)), height=int(model_version.config.get('height', 512)), width=int(model_version.config.get('width', 512)))
    if result.images[0] is None:
        raise ValueError('Generation produced no usable image.')
    if any(getattr(result, 'nsfw_content_detected', None) or []):
        raise ValueError('The generation adapter safety filter blocked this output; no substitute image is accepted.')
    return result.images[0]


def generate_outputs(experiment_id, job_id, token, update):
    import hashlib
    import io
    import secrets
    import time
    from types import SimpleNamespace
    from uuid import uuid4
    import torch
    from backend.artifact_storage import create_store, validate_upload
    from backend.database import Artifact, Experiment, Generation, Job, Session
    from backend.evaluation import digest
    from backend.evidence_records import materialized_cases, record_id
    from backend.leases import fence
    from backend.ml_metrics import unload_models
    with Session() as db:
        experiment = db.get(Experiment, experiment_id)
        manifest = experiment.manifest
        cases = materialized_cases(db, experiment)
    is_image = manifest['dataset']['task'] == 'text-to-image'
    try:
        for side in ['baseline', 'candidate']:
            model = SimpleNamespace(**manifest[side])
            for index, case in enumerate(cases):
                update(f'Generate {side} / {index + 1} of {len(cases)}', int(40 * index / len(cases)))
                key = record_id(experiment_id, case['id'], side, manifest['seed'])
                with Session() as db:
                    if db.get(Generation, key):
                        continue
                started = time.perf_counter()
                if torch.cuda.is_available():
                    torch.cuda.reset_peak_memory_stats()
                output = generate_image(model, case['input'], manifest['seed']) if is_image else generate_text(model, case['input'], manifest['seed'])
                provenance = {'source': 'local generation', 'manifest_checksum': manifest['checksum'], 'model_revision': model.revision, 'checkpoint': model.config['checkpoint'], 'settings': model.config, 'seed': manifest['seed'], 'prompt': case['input'], 'device': device(), 'torch': torch.__version__, 'elapsed_seconds': time.perf_counter() - started, 'peak_cuda_bytes': torch.cuda.max_memory_allocated() if torch.cuda.is_available() else None}
                update(f'Persist {side} / {case["id"]}', 40)
                with Session() as db:
                    fence(db, job_id, token)
                    if db.get(Job, job_id).cancelled:
                        from backend.worker import Cancelled
                        raise Cancelled()
                    if is_image:
                        stream = io.BytesIO()
                        output.save(stream, format='PNG')
                        attributes = validate_upload(stream, 'generated.png')
                        store = create_store()
                        attributes['metadata_json'].update(purpose='generated-image', storage_backend=store.kind, generation=provenance)
                        artifact = Artifact(id=str(uuid4()), project_id=experiment.project_id, owner_id=manifest['created_by'], experiment_id=experiment_id, filename='generated.png', storage_key=f'{hashlib.sha256(experiment.project_id.encode()).hexdigest()}/{secrets.token_hex(16)}', **attributes)
                        store.put(artifact.storage_key, stream, attributes)
                        db.add(artifact)
                        output = artifact.id
                        provenance['artifact_sha256'] = artifact.sha256
                    try:
                        db.add(Generation(id=key, experiment_id=experiment_id, case_id=record_id(experiment.dataset_id, case['id']), model_id=model.id, side=side, seed=manifest['seed'], output=output, checksum=digest(output), provenance=provenance))
                        db.commit()
                    except Exception:
                        db.rollback()
                        if is_image:
                            store.remove_failed_upload(artifact.storage_key)
                        raise
            text_model.cache_clear()
            image_model.cache_clear()
            unload_models()
    finally:
        text_model.cache_clear()
        image_model.cache_clear()
        unload_models()
