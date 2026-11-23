import json

import httpx2

from app.webhook import process_webhook


def test_process_webhook_replies():
    sent = {}

    def handler(request):
        assert str(request.url).endswith("imbot.message.add")
        sent["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": 1})

    transport = httpx2.MockTransport(handler)
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "справка", "DIALOG_ID": "27"}},
    }
    assert process_webhook(payload, 39, "client1", transport=transport) is True
    assert sent["body"]["DIALOG_ID"] == "27"
    assert sent["body"]["MESSAGE"] != ""


def test_process_webhook_ignores_non_message():
    def handler(request):
        raise AssertionError("не должен вызываться")

    transport = httpx2.MockTransport(handler)
    payload = {"event": "ONIMBOTDELETE", "data": {}}
    assert process_webhook(payload, 39, "client1", transport=transport) is False
