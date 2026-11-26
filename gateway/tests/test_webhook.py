import json
from datetime import date, timedelta

import httpx2

from app.bot import handle_message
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
    assert sent["body"]["MESSAGE"] == handle_message("справка")


def test_process_webhook_builds_live_report():
    sent = {}

    def handler(request):
        url = str(request.url)
        if "sitemap.xml" in url:
            return httpx2.Response(
                200,
                text=(
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    "</urlset>"
                ),
            )
        if "api.webmaster.yandex.net" in url:
            if "summary" in url:
                return httpx2.Response(
                    200,
                    json={
                        "sqi": 500,
                        "searchable_pages_count": 5932,
                        "excluded_pages_count": 1716,
                        "site_problems": {},
                    },
                )
            return httpx2.Response(200, json={"user_id": 1986275896})
        if "api-metrika.yandex.net" in url:
            params = dict(request.url.params)
            return httpx2.Response(
                200,
                json={
                    "data": [
                        {
                            "dimensions": [{"name": params["date1"]}],
                            "metrics": [10.0, 8.0],
                        }
                    ]
                },
            )
        sent["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": 1})

    transport = httpx2.MockTransport(handler)
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "отчёт", "DIALOG_ID": "27"}},
    }

    assert process_webhook(payload, 39, "client1", transport=transport) is True

    today = date.today()
    week_ago = today - timedelta(days=6)
    message = sent["body"]["MESSAGE"]
    assert "Отчёт за" in message
    assert f"{week_ago.isoformat()} — {today.isoformat()}" in message


def test_process_webhook_ignores_non_message():
    def handler(request):
        raise AssertionError("не должен вызываться")

    transport = httpx2.MockTransport(handler)
    payload = {"event": "ONIMBOTDELETE", "data": {}}
    assert process_webhook(payload, 39, "client1", transport=transport) is False


EMPTY_SITEMAP = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>'
)


def test_process_webhook_accepts_report_without_yo():
    sent = {}

    def handler(request):
        url = str(request.url)
        if "sitemap.xml" in url:
            return httpx2.Response(200, text=EMPTY_SITEMAP)
        if "api.webmaster.yandex.net" in url:
            if "summary" in url:
                return httpx2.Response(
                    200,
                    json={
                        "sqi": 500,
                        "searchable_pages_count": 10,
                        "excluded_pages_count": 1,
                        "site_problems": {},
                    },
                )
            if "all/history" in url:
                return httpx2.Response(200, json={"indicators": {}})
            return httpx2.Response(200, json={"user_id": 1986275896})
        if "api-metrika.yandex.net" in url:
            params = dict(request.url.params)
            if params.get("dimensions") == "ym:pv:URL":
                return httpx2.Response(200, json={"data": []})
            return httpx2.Response(
                200,
                json={
                    "data": [
                        {
                            "dimensions": [{"name": params["date1"]}],
                            "metrics": [10.0, 8.0],
                        }
                    ]
                },
            )
        sent["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": 1})

    transport = httpx2.MockTransport(handler)
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "ОТЧЕТ", "DIALOG_ID": "27"}},
    }

    assert process_webhook(payload, 39, "client1", transport=transport) is True
    assert "Отчёт за" in sent["body"]["MESSAGE"]


def test_process_webhook_reports_live_failure(monkeypatch):
    from app import webhook as webhook_module

    def broken(*args, **kwargs):
        raise RuntimeError("Метрика недоступна")

    monkeypatch.setattr(webhook_module.live, "build_live_report", broken)

    sent = {}

    def handler(request):
        sent["body"] = json.loads(request.content)
        return httpx2.Response(200, json={"result": 1})

    transport = httpx2.MockTransport(handler)
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "отчёт", "DIALOG_ID": "27"}},
    }

    assert process_webhook(payload, 39, "client1", transport=transport) is True
    assert sent["body"]["MESSAGE"] == (
        "Не удалось собрать отчёт: Метрика недоступна. Попробуйте позже."
    )
