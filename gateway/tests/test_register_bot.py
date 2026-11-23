import json

import httpx2

from app.bitrix import register_bot


def test_register_bot_returns_bot_id():
    def handler(request):
        assert str(request.url).endswith("imbot.v2.Bot.register")
        return httpx2.Response(200, json={"result": {"bot": {"id": 1529}}})

    transport = httpx2.MockTransport(handler)
    bot_id = register_bot("seo_agent", "secret", "SEO Agent", transport=transport)
    assert bot_id == 1529


def test_register_bot_sends_fields():
    captured = {}

    def handler(request):
        captured["fields"] = json.loads(request.content)["fields"]
        return httpx2.Response(200, json={"result": {"bot": {"id": 1}}})

    transport = httpx2.MockTransport(handler)
    register_bot("seo_agent", "secret", "SEO Agent", transport=transport)

    fields = captured["fields"]
    assert fields["code"] == "seo_agent"
    assert fields["botToken"] == "secret"
    assert fields["type"] == "bot"
    assert fields["eventMode"] == "fetch"
    assert fields["properties"]["name"] == "SEO Agent"
