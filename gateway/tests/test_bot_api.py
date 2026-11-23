import json

import httpx2

from app.bitrix import get_events, send_message


def test_get_events_returns_queue():
    def handler(request):
        assert str(request.url).endswith("imbot.v2.Event.get")
        return httpx2.Response(
            200, json={"result": {"events": [], "nextOffset": 0, "hasMore": False}}
        )

    transport = httpx2.MockTransport(handler)
    result = get_events(1529, "secret", transport=transport)
    assert result == {"events": [], "nextOffset": 0, "hasMore": False}


def test_get_events_sends_params():
    captured = {}

    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx2.Response(
            200, json={"result": {"events": [], "nextOffset": 0, "hasMore": False}}
        )

    transport = httpx2.MockTransport(handler)
    get_events(1529, "secret", offset=5, limit=10, transport=transport)

    body = captured["body"]
    assert body["botId"] == 1529
    assert body["botToken"] == "secret"
    assert body["offset"] == 5
    assert body["limit"] == 10


def test_send_message_returns_result():
    def handler(request):
        assert str(request.url).endswith("imbot.v2.Chat.Message.send")
        return httpx2.Response(200, json={"result": {"messageId": 41048}})

    transport = httpx2.MockTransport(handler)
    result = send_message(1529, "secret", "123", "Привет", transport=transport)
    assert result == {"messageId": 41048}


def test_send_message_sends_text():
    captured = {}

    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": {"messageId": 1}})

    transport = httpx2.MockTransport(handler)
    send_message(1529, "secret", "123", "Привет", transport=transport)

    body = captured["body"]
    assert body["dialogId"] == "123"
    assert body["fields"]["message"] == "Привет"
