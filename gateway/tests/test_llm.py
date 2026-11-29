import json

import httpx2
import pytest
from pydantic import SecretStr

from app.config import settings
from app.llm import LLMError, complete


@pytest.fixture(autouse=True)
def llm_settings(monkeypatch):
    monkeypatch.setattr(settings, "llm_base_url", "https://llm.example/v1")
    monkeypatch.setattr(settings, "llm_api_key", SecretStr("test-key"))


def test_complete_returns_text():
    def handler(request):
        return httpx2.Response(200, json={"choices": [{"message": {"content": "ответ"}}]})

    transport = httpx2.MockTransport(handler)
    assert complete("m1", "система", "вопрос", transport=transport) == "ответ"


def test_complete_sends_model_and_messages():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"choices": [{"message": {"content": "ответ"}}]})

    transport = httpx2.MockTransport(handler)
    complete("m1", "система", "вопрос", transport=transport)

    assert captured["url"] == "https://llm.example/v1/chat/completions"
    body = captured["body"]
    assert body["model"] == "m1"
    assert body["messages"] == [
        {"role": "system", "content": "система"},
        {"role": "user", "content": "вопрос"},
    ]


def test_complete_sends_authorization_header():
    captured = {}

    def handler(request):
        captured["authorization"] = request.headers["authorization"]
        captured["content_type"] = request.headers["content-type"]
        return httpx2.Response(200, json={"choices": [{"message": {"content": "ответ"}}]})

    transport = httpx2.MockTransport(handler)
    complete("m1", "система", "вопрос", transport=transport)

    assert "test-key" in captured["authorization"]
    assert "application/json" in captured["content_type"]


def test_complete_raises_without_choices():
    def handler(request):
        return httpx2.Response(200, json={"error": {"message": "нет вариантов"}})

    transport = httpx2.MockTransport(handler)
    with pytest.raises(LLMError):
        complete("m1", "система", "вопрос", transport=transport)


def test_complete_raises_on_empty_content():
    def handler(request):
        return httpx2.Response(200, json={"choices": [{"message": {"content": ""}}]})

    transport = httpx2.MockTransport(handler)
    with pytest.raises(LLMError):
        complete("m1", "система", "вопрос", transport=transport)


def test_complete_raises_on_bad_status():
    def handler(request):
        return httpx2.Response(500, json={"error": {"message": "сбой"}})

    transport = httpx2.MockTransport(handler)
    with pytest.raises(LLMError):
        complete("m1", "система", "вопрос", transport=transport)


def test_complete_raises_on_network_error():
    def handler(request):
        raise httpx2.ConnectError("connection refused")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(LLMError):
        complete("m1", "система", "вопрос", transport=transport)
