import httpx2
import pytest

from app.config import settings
from app.webmaster import (
    WebmasterError,
    get_host_summary,
    get_popular_queries,
    get_user_id,
    list_hosts,
)


@pytest.fixture(autouse=True)
def webmaster_token(monkeypatch):
    monkeypatch.setattr(settings, "yandex_oauth_token", "test-oauth")


def test_get_user_id_requests_user():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["authorization"]
        return httpx2.Response(200, json={"user_id": 1986275896})

    transport = httpx2.MockTransport(handler)
    assert get_user_id(transport=transport) == 1986275896
    assert captured["url"] == "https://api.webmaster.yandex.net/v4/user/"
    assert captured["authorization"] == "OAuth test-oauth"


def test_list_hosts_parses_hosts():
    def handler(request):
        assert str(request.url) == "https://api.webmaster.yandex.net/v4/user/1986275896/hosts/"
        return httpx2.Response(
            200,
            json={
                "hosts": [
                    {
                        "host_id": "https:neolombard.ru:443",
                        "unicode_host_url": "https://neolombard.ru/",
                        "verified": True,
                    }
                ]
            },
        )

    transport = httpx2.MockTransport(handler)
    assert list_hosts(1986275896, transport=transport) == [
        {"host_id": "https:neolombard.ru:443", "url": "https://neolombard.ru/"}
    ]


def test_get_host_summary_parses_fields():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        return httpx2.Response(
            200,
            json={
                "sqi": 500,
                "excluded_pages_count": 1716,
                "searchable_pages_count": 5932,
                "site_problems": {"fatal": 0, "critical": 2},
                "extra_field": "не нужен",
            },
        )

    transport = httpx2.MockTransport(handler)
    summary = get_host_summary(1986275896, "https:neolombard.ru:443", transport=transport)

    assert "/hosts/https:neolombard.ru:443/summary/" in captured["url"]
    assert summary == {
        "sqi": 500,
        "searchable_pages_count": 5932,
        "excluded_pages_count": 1716,
        "site_problems": {"fatal": 0, "critical": 2},
    }


def test_get_popular_queries_parses_queries():
    captured = {}

    def handler(request):
        captured["url"] = str(request.url)
        captured["indicators"] = request.url.params.get_list("query_indicator")
        captured["params"] = dict(request.url.params)
        return httpx2.Response(
            200,
            json={
                "count": 2,
                "queries": [
                    {
                        "query_text": "ломбард москва",
                        "indicators": {"TOTAL_SHOWS": 1417, "TOTAL_CLICKS": 402},
                    },
                    {
                        "query_text": "займ под залог",
                        "indicators": {"TOTAL_SHOWS": 87},
                    },
                ],
            },
        )

    transport = httpx2.MockTransport(handler)
    rows = get_popular_queries(
        1986275896, "https:neolombard.ru:443", "2026-11-10", "2026-11-16", transport=transport
    )

    assert "/hosts/https:neolombard.ru:443/search-queries/popular/" in captured["url"]
    assert captured["indicators"] == ["TOTAL_SHOWS", "TOTAL_CLICKS"]
    assert captured["params"]["device_type_indicator"] == "ALL"
    assert captured["params"]["order_by"] == "TOTAL_SHOWS"
    assert captured["params"]["date1"] == "2026-11-10"
    assert captured["params"]["date2"] == "2026-11-16"
    assert captured["params"]["limit"] == "500"
    assert rows == [
        {"query": "ломбард москва", "shows": 1417, "clicks": 402},
        {"query": "займ под залог", "shows": 87, "clicks": 0},
    ]


def test_get_user_id_raises_on_bad_status():
    def handler(request):
        return httpx2.Response(401, json={"error": "UNAUTHORIZED"})

    transport = httpx2.MockTransport(handler)
    with pytest.raises(WebmasterError):
        get_user_id(transport=transport)
