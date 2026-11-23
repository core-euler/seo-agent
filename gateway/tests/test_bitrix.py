import json

import httpx2

from app.bitrix import BitrixError, call, send_message


def test_call_returns_result():
    def handler(request):
        return httpx2.Response(200, json={"result": {"ok": True}})

    transport = httpx2.MockTransport(handler)
    assert call("some.method", {"a": 1}, transport=transport) == {"ok": True}


def test_call_raises_on_error():
    def handler(request):
        return httpx2.Response(
            200, json={"error": "BOT_NOT_FOUND", "error_description": "бот не найден"}
        )

    transport = httpx2.MockTransport(handler)
    try:
        call("some.method", {}, transport=transport)
    except BitrixError as exc:
        assert exc.code == "BOT_NOT_FOUND"
    else:
        raise AssertionError("ожидалась BitrixError")


def test_send_message_returns_result():
    def handler(request):
        assert str(request.url).endswith("imbot.message.add")
        return httpx2.Response(200, json={"result": 123})

    transport = httpx2.MockTransport(handler)
    assert send_message(39, "client1", "27", "Привет", transport=transport) == 123


def test_send_message_sends_fields():
    captured = {}

    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": 123})

    transport = httpx2.MockTransport(handler)
    send_message(39, "client1", "27", "Привет", transport=transport)

    body = captured["body"]
    assert body["BOT_ID"] == 39
    assert body["DIALOG_ID"] == "27"
    assert body["MESSAGE"] == "Привет"
    assert body["CLIENT_ID"] == "client1"
