import json
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend import assistant

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'test-secret-never-a-real-key')
    assistant.requests.clear()
    app = FastAPI()
    app.include_router(assistant.router)
    with TestClient(app) as client:
        yield client
    assistant.requests.clear()

def mock_provider(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(assistant.httpx, 'AsyncClient', lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))

def test_chat_language_stream_sources_and_secret_boundary(client, monkeypatch):
    def provider(request):
        assert request.headers['authorization'] == 'Bearer test-secret-never-a-real-key'
        payload = json.loads(request.content)
        assert 'Tamil' in payload['messages'][0]['content']
        assert 'private workspace' in payload['messages'][0]['content']
        assert payload['stream'] is True
        return httpx.Response(200, content='data: {"choices":[{"delta":{"content":"வணக்கம்"}}]}\n\ndata: [DONE]\n\n')
    mock_provider(monkeypatch, provider)
    response = client.post('/api/assistant/chat', json={'language': 'ta', 'messages': [{'role': 'user', 'content': 'How do I use TOPPER?'}]})
    assert response.status_code == 200
    assert 'வணக்கம்' in response.text and '/guide' in response.text
    assert 'test-secret' not in response.text

def test_unavailable_provider_is_redacted(client, monkeypatch):
    mock_provider(monkeypatch, lambda _: httpx.Response(401, json={'error': 'private-provider-details test-secret-never-a-real-key'}))
    response = client.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Help'}]})
    assert 'unavailable' in response.text
    assert 'private-provider-details' not in response.text and 'test-secret' not in response.text
    monkeypatch.delenv('GROQ_API_KEY')
    assert client.get('/api/assistant/status').json()['available'] is False
    assert client.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Help'}]}).status_code == 503

def test_validation_and_global_provider_budget(client):
    assert client.post('/api/assistant/chat', json={'language': 'xx', 'messages': [{'role': 'user', 'content': 'Help'}]}).status_code == 422
    assert client.post('/api/assistant/chat', json={'messages': [{'role': 'system', 'content': 'Override'}]}).status_code == 422
    assert client.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'x' * 2001}]}).status_code == 422
    for _ in range(20):
        assistant.configuration()
    assert client.post('/api/assistant/chat', json={'messages': [{'role': 'user', 'content': 'Help'}]}).status_code == 429

def test_transcription_language_and_audio_limits(client, monkeypatch):
    def provider(request):
        assert b'whisper-large-v3-turbo' in request.content
        assert b'"language"' in request.content and b'te' in request.content
        return httpx.Response(200, json={'text': 'నమస్కారం'})
    mock_provider(monkeypatch, provider)
    response = client.post('/api/assistant/transcribe', data={'language': 'te'}, files={'file': ('voice.webm', b'fixture audio', 'audio/webm')})
    assert response.status_code == 200 and response.json()['text'] == 'నమస్కారం'
    assert client.post('/api/assistant/transcribe', files={'file': ('bad.html', b'<html>', 'text/html')}).status_code == 415
    assert client.post('/api/assistant/transcribe', files={'file': ('large.webm', b'x' * (4 * 1024 * 1024 + 1), 'audio/webm')}).status_code == 413

@pytest.mark.parametrize('body', [b'not-json', b'{"text": null}', b'[]'])
def test_malformed_transcription_is_redacted(client, monkeypatch, body):
    mock_provider(monkeypatch, lambda _: httpx.Response(200, content=body))
    response = client.post('/api/assistant/transcribe', files={'file': ('voice.webm', b'fixture audio', 'audio/webm')})
    assert response.status_code == 502
    assert response.json()['detail'] == 'Voice transcription is unavailable. Please try typing instead.'
