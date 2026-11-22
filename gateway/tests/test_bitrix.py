import httpx2

from app.bitrix import call
from app.config import settings

def fake_handler(request):
    assert str(request.url) == f"{settings.bitrix_webhook_url}imbot.v2.Bot.register"
    return httpx2.Response(200, json={"result": {"ok": True}})

def test_call_returns_result():
    transport = httpx2.MockTransport(fake_handler)
    result = call("imbot.v2.Bot.register", {"botId": 1}, transport=transport)
    assert result == {"ok": True}