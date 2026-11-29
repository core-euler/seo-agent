from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app import router as router_module
from app.main import app

client = TestClient(app)


@pytest.fixture
def captured(monkeypatch):
    calls = {}

    monkeypatch.setattr(router_module, "read_bot_id", lambda: 39)

    def fake_process(payload, bot_id, client_id):
        calls["payload"] = payload
        calls["bot_id"] = bot_id
        calls["client_id"] = client_id

    monkeypatch.setattr(router_module, "process_webhook", fake_process)
    return calls


def test_json_payload(captured):
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "справка", "DIALOG_ID": "27"}},
    }

    response = client.post("/bot/events?CLIENT_ID=seo_agent", json=payload)

    assert response.status_code == 200
    assert captured["payload"] == payload
    assert captured["bot_id"] == 39


def test_form_payload(captured):
    body = urlencode(
        {
            "event": "ONIMBOTMESSAGEADD",
            "data[PARAMS][MESSAGE]": "отчет",
            "data[PARAMS][DIALOG_ID]": "61577",
        }
    )

    response = client.post(
        "/bot/events?CLIENT_ID=seo_agent",
        content=body,
        headers={"content-type": "application/x-www-form-urlencoded"},
    )

    assert response.status_code == 200
    assert captured["payload"] == {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "отчет", "DIALOG_ID": "61577"}},
    }
