import json

import httpx2

from app.bot import handle_message
from app.poller import poll_once


def make_handler(sent):
    def handler(request):
        url = str(request.url)
        if url.endswith("imbot.v2.Event.get"):
            return httpx2.Response(
                200,
                json={
                    "result": {
                        "events": [
                            {
                                "type": "ONIMBOTV2MESSAGEADD",
                                "data": {
                                    "message": {"text": "справка"},
                                    "chat": {"dialogId": "123"},
                                },
                            }
                        ],
                        "nextOffset": 402,
                        "hasMore": False,
                    }
                },
            )
        if url.endswith("imbot.v2.Chat.Message.send"):
            sent["body"] = json.loads(request.content)
            return httpx2.Response(200, json={"result": {"messageId": 1}})
        return httpx2.Response(404, json={"error": "UNKNOWN_METHOD"})

    return handler


def test_poll_once_replies_and_returns_offset():
    sent = {}
    transport = httpx2.MockTransport(make_handler(sent))

    next_offset = poll_once(1529, "secret", offset=0, transport=transport)
    assert next_offset == 402


def test_poll_once_sends_reply_to_sender():
    sent = {}
    transport = httpx2.MockTransport(make_handler(sent))

    poll_once(1529, "secret", offset=0, transport=transport)

    assert sent["body"]["dialogId"] == "123"
    assert sent["body"]["fields"]["message"] == handle_message("справка")
