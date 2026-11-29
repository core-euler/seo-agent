import json

import httpx2

from app.bitrix import register_bot


def test_register_bot_returns_id():
    def handler(request):
        assert str(request.url).endswith("imbot.register")
        return httpx2.Response(200, json={"result": "39"})

    transport = httpx2.MockTransport(handler)
    bot_id = register_bot(
        "seo_agent", "SEO Agent", "client1", "https://x/bot/events", transport=transport
    )
    assert bot_id == 39


def test_register_bot_sends_fields():
    captured = {}

    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": "39"})

    transport = httpx2.MockTransport(handler)
    register_bot("seo_agent", "SEO Agent", "client1", "https://x/bot/events", transport=transport)

    body = captured["body"]
    assert body["CODE"] == "seo_agent"
    assert body["TYPE"] == "B"
    assert body["EVENT_HANDLER"] == "https://x/bot/events"
    assert body["CLIENT_ID"] == "client1"
    assert body["PROPERTIES"]["NAME"] == "SEO Agent"
