from datetime import date

import httpx2

from app.live import build_live_report

ANCHOR = "2026-11-17"


def _make_handler(calls):
    def handler(request):
        params = dict(request.url.params)
        calls.append(params)
        date1 = params["date1"]
        if date1 == "2026-11-11":
            visits = 50
        else:
            visits = 100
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

    return handler


def test_build_live_report_builds_text():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    text = build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        min_volume=30,
        transport=transport,
    )

    assert "2026-11-11 — 2026-11-17" in text
    assert "визитов 50, было 100" in text
    assert "Ожидаемые:\nнет" in text


def test_build_live_report_requests_history_years():
    calls = []
    transport = httpx2.MockTransport(_make_handler(calls))

    build_live_report(
        counter_id=86162049,
        anchor=ANCHOR,
        events_path="/nonexistent/events.json",
        min_volume=30,
        transport=transport,
    )

    anchor_date = date.fromisoformat(ANCHOR)
    assert calls[0]["date1"] == "2026-11-11"
    assert calls[0]["date2"] == ANCHOR
    assert calls[1]["date1"] == "2026-11-04"
    assert calls[1]["date2"] == "2026-11-10"

    history = calls[2:]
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
