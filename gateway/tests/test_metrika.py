import pytest
from pydantic import SecretStr
import httpx2

from app.config import settings
from app.metrika import MetrikaError, get_daily_traffic, get_top_pages, list_counters


@pytest.fixture(autouse=True)
def metrika_token(monkeypatch):
    monkeypatch.setattr(settings, "yandex_oauth_token", SecretStr("test-oauth"))


def test_list_counters_requests_counters():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["authorization"]
        return httpx2.Response(
            200,
            json={
                "counters": [
                    {
                        "id": 86162049,
                        "name": "Ломбард / Нео Ломбард",
                        "site": "neolombard.ru",
                        "status": "Active",
                    }
                ]
            },
        )

    transport = httpx2.MockTransport(handler)
    counters = list_counters(transport=transport)

    assert captured["url"] == "https://api-metrika.yandex.net/management/v1/counters"
    assert captured["authorization"] == "OAuth test-oauth"
    assert counters == [
        {"id": 86162049, "name": "Ломбард / Нео Ломбард", "site": "neolombard.ru"}
    ]


def test_get_daily_traffic_requests_stat():
    captured = {}

    def handler(request):
        captured["path"] = request.url.path
        captured["params"] = dict(request.url.params)
        captured["authorization"] = request.headers["authorization"]
        return httpx2.Response(
            200,
            json={
                "data": [
                    {
                        "dimensions": [{"name": "2026-11-17"}],
                        "metrics": [1417.0, 1102.0],
                    }
                ]
            },
        )

    transport = httpx2.MockTransport(handler)
    rows = get_daily_traffic(86162049, "2026-11-17", "2026-11-17", transport=transport)

    assert captured["path"] == "/stat/v1/data"
    assert captured["params"]["ids"] == "86162049"
    assert captured["params"]["metrics"] == "ym:s:visits,ym:s:users"
    assert captured["params"]["dimensions"] == "ym:s:date"
    assert captured["params"]["date1"] == "2026-11-17"
    assert captured["params"]["date2"] == "2026-11-17"
    assert captured["authorization"] == "OAuth test-oauth"
    assert rows == [{"date": "2026-11-17", "visits": 1417, "users": 1102}]


def test_list_counters_raises_on_bad_status():
    def handler(request):
        return httpx2.Response(403, json={"message": "доступ запрещён"})

    transport = httpx2.MockTransport(handler)
    with pytest.raises(MetrikaError):
        list_counters(transport=transport)


def test_get_daily_traffic_raises_on_network_error():
    def handler(request):
        raise httpx2.ConnectError("connection refused")

    transport = httpx2.MockTransport(handler)
    with pytest.raises(MetrikaError):
        get_daily_traffic(86162049, "2026-11-17", "2026-11-17", transport=transport)


def test_get_top_pages_requests_and_parses():
    captured = {}

    def handler(request):
        captured["path"] = request.url.path
        captured["params"] = dict(request.url.params)
        return httpx2.Response(
            200,
            json={
                "data": [
                    {
                        "dimensions": [
                            {
                                "name": "https://neolombard.ru/catalog/",
                                "favicon": "https://neolombard.ru/favicon.ico",
                            }
                        ],
                        "metrics": [443.0],
                    }
                ]
            },
        )

    transport = httpx2.MockTransport(handler)
    rows = get_top_pages(86162049, "2026-11-11", "2026-11-17", transport=transport)

    assert captured["path"] == "/stat/v1/data"
    assert captured["params"]["ids"] == "86162049"
    assert captured["params"]["metrics"] == "ym:pv:pageviews"
    assert captured["params"]["dimensions"] == "ym:pv:URL"
    assert captured["params"]["date1"] == "2026-11-11"
    assert captured["params"]["date2"] == "2026-11-17"
    assert captured["params"]["limit"] == "10"
    assert captured["params"]["sort"] == "-ym:pv:pageviews"
    assert rows == [{"url": "https://neolombard.ru/catalog/", "pageviews": 443}]
