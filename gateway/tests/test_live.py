from datetime import date

import httpx2

from app import live
from app.live import build_live_report

ANCHOR = "2026-11-17"
SITEMAP_URL = "https://neolombard.ru/sitemap.xml"
HOST_ID = "https:neolombard.ru:443"
SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://neolombard.ru/</loc></url>
  <url><loc>https://neolombard.ru/missing</loc></url>
</urlset>
"""
PAGE = """<html><head><title>Ломбард</title>
<meta name="description" content="Займы под залог."></head></html>"""


def _make_handler(calls, page_current=443, page_history=443, down=()):
    def handler(request):
        url = str(request.url)
        if "sitemap.xml" in url:
            if "sitemap" in down:
                raise httpx2.ConnectError("sitemap недоступен")
            return httpx2.Response(200, text=SITEMAP)
        if "api.webmaster.yandex.net" in url:
            if "webmaster" in down:
                raise httpx2.ConnectError("Вебмастер недоступен")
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
            if "all/history" in url:
                date_from = request.url.params["date_from"]
                shows = 840.0 if date_from == "2026-11-11" else 800.0
                return httpx2.Response(
                    200,
                    json={
                        "indicators": {
                            "TOTAL_SHOWS": [
                                {
                                    "date": f"{date_from}T00:00:00.000+03:00",
                                    "value": shows,
                                }
                            ],
                            "TOTAL_CLICKS": [
                                {
                                    "date": f"{date_from}T00:00:00.000+03:00",
                                    "value": 120.0,
                                }
                            ],
                        }
                    },
                )
            return httpx2.Response(200, json={"user_id": 1986275896})
        if "api-metrika.yandex.net" in url:
            params = dict(request.url.params)
            calls.append(params)
            if params.get("dimensions") == "ym:pv:URL":
                pageviews = (
                    page_current if params["date1"] == "2026-11-11" else page_history
                )
                return httpx2.Response(
                    200,
                    json={
                        "data": [
                            {
                                "dimensions": [
                                    {"name": "https://neolombard.ru/catalog/"}
                                ],
                                "metrics": [float(pageviews)],
                            }
                        ]
                    },
                )
            date1 = params["date1"]
            visits = 50 if date1 == "2026-11-11" else 100
            return httpx2.Response(
                200,
                json={
                    "data": [
                        {
                            "dimensions": [{"name": date1}],
                            "metrics": [float(visits), float(visits - 10)],
                        }
                    ]
                },
            )
        if url.endswith("/missing"):
            return httpx2.Response(404, text="нет страницы")
        return httpx2.Response(200, text=PAGE)

    return handler


def test_build_live_report_builds_text():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert "2026-11-11 — 2026-11-17" in text
    assert "визитов 50, было 100" in text
    assert "Ожидаемые:\nнет" in text
    assert "Индексация: ИКС 500, страниц в поиске 5932, исключено 1716" in text
    assert "https://neolombard.ru/catalog/ — 443" in text
    assert "Поисковая видимость: показов 840, аномалия — отклонение от обычного уровня" in text


def test_build_live_report_page_decline():
    calls = []
    transport = httpx2.MockTransport(
        _make_handler(calls, page_current=100, page_history=443)
    )

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    line = (
        "https://neolombard.ru/catalog/ — просмотров 100, медиана 443, "
        "изменение -77.4%, аномалия — отклонение от обычного уровня"
    )
    assert f"- {line}" in text
    assert "Просадки по страницам" not in text


def test_build_live_report_page_verdict_details(monkeypatch):
    captured = {}

    def fake_report(**kwargs):
        captured.update(kwargs)
        return "отчёт"

    monkeypatch.setattr(live, "build_report_from_traffic", fake_report)

    calls = []
    transport = httpx2.MockTransport(
        _make_handler(calls, page_current=207, page_history=320)
    )

    build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert captured["page_verdicts"] == [
        {
            "url": "https://neolombard.ru/catalog/",
            "pageviews": 207,
            "median": 320.0,
            "change_pct": -35.3,
            "verdict": "anomaly",
            "reason": "вне коридора без объяснения",
        }
    ]


def test_build_live_report_includes_scan_errors():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert "Технические ошибки:" in text
    assert "- страница https://neolombard.ru/missing: код 404" in text
    assert "нет title" not in text


def test_build_live_report_requests_history_years():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    anchor_date = date.fromisoformat(ANCHOR)
    traffic = [call for call in calls if call.get("dimensions") != "ym:pv:URL"]
    assert traffic[0]["date1"] == "2026-11-11"
    assert traffic[0]["date2"] == ANCHOR
    assert traffic[1]["date1"] == "2026-11-04"
    assert traffic[1]["date2"] == "2026-11-10"

    history = traffic[2:]
    assert len(history) == 3
    assert [date.fromisoformat(call["date1"]).year for call in history] == [
        anchor_date.year - 1,
        anchor_date.year - 2,
        anchor_date.year - 3,
    ]
    for call in history:
        date1 = date.fromisoformat(call["date1"])
        date2 = date.fromisoformat(call["date2"])
        assert date1.weekday() == 0
        assert date2.weekday() == 6
        assert date1.isocalendar().week == anchor_date.isocalendar().week


def test_build_live_report_without_webmaster():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls, down=("webmaster",)))

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert "2026-11-11 — 2026-11-17" in text
    assert "визитов 50, было 100" in text
    assert "Индексация" not in text
    assert "Поисковая видимость" not in text


def test_build_live_report_without_scanner():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls, down=("sitemap",)))

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert "2026-11-11 — 2026-11-17" in text
    assert "Индексация: ИКС 500" in text
    assert "Технические ошибки:\nнет" in text


def test_build_live_report_uses_scan_limit(monkeypatch):
    from app.config import settings

    captured = {}

    def fake_scan(sitemap_url, transport=None, limit=0):
        captured["sitemap_url"] = sitemap_url
        captured["limit"] = limit
        return []

    monkeypatch.setattr(live, "scan_site", fake_scan)
    monkeypatch.setattr(settings, "scan_limit", 7)

    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        sitemap_url=SITEMAP_URL,
        host_id=HOST_ID,
        min_volume=30,
        transport=transport,
    )

    assert captured["sitemap_url"] == SITEMAP_URL
    assert captured["limit"] == 7
