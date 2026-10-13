"""Pinned, local model metrics. No remote judges and no simulated semantic scores."""
import os
import re
import hashlib
from pathlib import Path
from functools import lru_cache
from importlib.util import find_spec
from importlib.metadata import version

DEFAULT_BERT = ('distilbert/distilbert-base-uncased', '12040accade4e8a0f71eabdb258fecc2e7e948be')
DEFAULT_CLIP = ('openai/clip-vit-base-patch32', '3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268')


def enabled():
    return os.getenv('ENABLE_ML_METRICS', 'false').lower() == 'true'


def bert_contract():
    model = os.getenv('BERTSCORE_MODEL_ID', DEFAULT_BERT[0])
    revision = os.getenv('BERTSCORE_REVISION', DEFAULT_BERT[1])
    if not re.fullmatch(r'[a-f0-9]{40}', revision):
        raise ValueError('BERTScore requires an immutable 40-character checkpoint revision.')
    layers = int(os.getenv('BERTSCORE_LAYERS', '6'))
    if layers < 1:
        raise ValueError('BERTScore layers must be positive.')
    return {'model': model, 'revision': revision, 'tokenizer_revision': revision, 'tokenizer': 'slow', 'num_layers': layers, 'rescale_with_baseline': False, 'idf': False, 'language': 'en', 'batch_size': 8, 'max_length': 512, 'references': 'single', 'precision': 'float32', 'transformers': version('transformers') if find_spec('transformers') else None}


def clip_contract():
    revision = os.getenv('CLIP_REVISION', DEFAULT_CLIP[1])
    if not re.fullmatch(r'[a-f0-9]{40}', revision):
        raise ValueError('CLIP requires an immutable 40-character revision.')
    return {'model': os.getenv('CLIP_MODEL_ID', DEFAULT_CLIP[0]), 'revision': revision, 'tokenizer_revision': revision, 'preprocessing': 'pinned CLIPProcessor RGB, shortest edge 224, bicubic center crop, checkpoint normalization', 'max_length': 77, 'formula': '2.5 * max(cosine(image,text),0)', 'transformers': version('transformers') if find_spec('transformers') else None}


def inception_contract():
    return {'encoder': 'inception-v3-compat', 'weights_sha256': os.getenv('INCEPTION_WEIGHTS_SHA256'), 'features': ['2048', 'logits_unbiased'], 'preprocessing': 'RGB uint8, PIL bilinear 299x299 then torch-fidelity compatibility normalization', 'isc_splits': 10, 'fid_min_samples': 2049, 'uncertainty': 'paired delete-group jackknife, 10 groups, shared real-reference collection; approximate 95% normal interval', 'torch_fidelity': version('torch-fidelity') if find_spec('torch_fidelity') else None}


def capability(name):
    package = {'bertscore': 'bert_score', 'clipscore': 'transformers', 'fid': 'torch_fidelity', 'inception': 'torch_fidelity'}[name]
    ready = enabled() and find_spec('torch') is not None and find_spec(package) is not None
    if name in ['fid', 'inception']:
        ready = ready and Path(os.getenv('INCEPTION_WEIGHTS_PATH', '')).is_file() and bool(re.fullmatch(r'[a-f0-9]{64}', os.getenv('INCEPTION_WEIGHTS_SHA256', '')))
    return ready


def device():
    import torch
    configured = os.getenv('ML_DEVICE', 'auto')
    selected = 'cuda' if configured == 'auto' and torch.cuda.is_available() else 'cpu' if configured == 'auto' else configured
    if selected.startswith('cuda') and not torch.cuda.is_available():
        raise RuntimeError('CUDA was requested but this worker has no usable CUDA runtime.')
    return selected


@lru_cache(maxsize=1)
def bert_scorer():
    from huggingface_hub import snapshot_download
    from bert_score import BERTScorer
    contract = bert_contract()
    path = snapshot_download(contract['model'], revision=contract['revision'], allow_patterns=['*.json', '*.txt', '*.safetensors'])
    return BERTScorer(model_type=path, num_layers=contract['num_layers'], batch_size=8, device=device(), idf=False, rescale_with_baseline=False, lang='en', use_fast_tokenizer=False)


def score_bert(candidates, references):
    if len(candidates) != len(references) or not candidates:
        raise ValueError('BERTScore needs matching nonempty input collections.')
    scorer = bert_scorer()
    precision, recall, f1 = scorer.score(candidates, references, batch_size=8)
    return [{'precision': float(p), 'recall': float(r), 'f1': float(f)} for p, r, f in zip(precision.cpu(), recall.cpu(), f1.cpu())]


@lru_cache(maxsize=1)
def clip_model():
    from transformers import CLIPModel, CLIPProcessor
    model_id = os.getenv('CLIP_MODEL_ID', DEFAULT_CLIP[0])
    revision = os.getenv('CLIP_REVISION', DEFAULT_CLIP[1])
    if not re.fullmatch(r'[a-f0-9]{40}', revision):
        raise ValueError('CLIP requires a pinned 40-character revision.')
    processor = CLIPProcessor.from_pretrained(model_id, revision=revision, trust_remote_code=False)
    # Upstream OpenAI CLIP has pinned .bin weights; torch >=2.6 weights-only loading prohibits arbitrary pickle execution.
    model = CLIPModel.from_pretrained(model_id, revision=revision, trust_remote_code=False, use_safetensors=False, weights_only=True).to(device()).eval()
    return model, processor


def score_clip(images, prompts):
    if len(images) != len(prompts) or not images:
        raise ValueError('CLIPScore needs matching images and prompts.')
    import torch
    model, processor = clip_model()
    scores = []
    with torch.inference_mode():
        for image, prompt in zip(images, prompts):
            inputs = processor(text=[prompt], images=[image.convert('RGB')], return_tensors='pt', padding=True, truncation=True, max_length=77).to(device())
            output = model(**inputs)
            image_features = output.image_embeds / output.image_embeds.norm(dim=-1, keepdim=True)
            text_features = output.text_embeds / output.text_embeds.norm(dim=-1, keepdim=True)
            # CLIPScore convention: 2.5 * max(cosine alignment, 0), reported on 0–2.5 scale.
            scores.append(float(2.5 * torch.clamp((image_features * text_features).sum(dim=-1), min=0).item()))
    return scores


@lru_cache(maxsize=1)
def inception_model():
    import torch
    from torch_fidelity.feature_extractor_inceptionv3 import FeatureExtractorInceptionV3
    path = Path(os.environ['INCEPTION_WEIGHTS_PATH'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != inception_contract()['weights_sha256']:
        raise ValueError('Inception checkpoint SHA-256 does not match the frozen configuration.')
    if tuple(int(v) for v in torch.__version__.split('+')[0].split('.')[:2]) < (2, 6):
        raise RuntimeError('Inception weights require torch >= 2.6 weights-only loading.')
    os.environ['TORCH_FORCE_WEIGHTS_ONLY_LOAD'] = '1'
    return FeatureExtractorInceptionV3('inception-v3-compat', ['2048', 'logits_unbiased'], feature_extractor_weights_path=str(path)).to(device()).eval()


def unload_models():
    # One heavy model at a time fits the 4 GB worker budget.
    bert_scorer.cache_clear()
    clip_model.cache_clear()
    inception_model.cache_clear()
    import gc
    gc.collect()
    if find_spec('torch'):
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
