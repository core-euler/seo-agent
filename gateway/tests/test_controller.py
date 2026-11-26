from app.controller import build_report_from_traffic, run_report


def test_run_report_anomaly():
    text = run_report(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 50, "users": 40}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        active_events=[],
        median=100.0,
        std=10.0,
        min_volume=30,
        technical_errors=["404 на /old-page/"],
    )

    assert "2026-11-16 — 2026-11-22" in text
    assert "Аномалии:" in text
    assert "- отклонение от обычного уровня" in text
    assert "- 404 на /old-page/" in text


def test_run_report_norm():
    text = run_report(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 105, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        active_events=[],
        median=100.0,
        std=10.0,
        min_volume=30,
        technical_errors=[],
    )

    assert "вне коридора" not in text
    assert "Аномалии:\nнет" in text


def test_run_report_zero_baseline():
    text = run_report(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 15, "users": 10}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 0, "users": 0}],
        active_events=[],
        median=15.0,
        std=2.0,
        min_volume=10,
        technical_errors=[],
    )

    assert "изменение не применимо" in text


def test_build_report_from_traffic():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
    )

    assert "2026-11-16 — 2026-11-22" in text
    assert "визитов 120, было 100" in text


def test_build_report_from_traffic_empty_history():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 50, "users": 40}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 40, "users": 30}],
        history_visits=[],
        active_events=[],
        technical_errors=[],
        min_volume=30,
    )

    assert "2026-11-16 — 2026-11-22" in text
    assert "Сводка трафика" in text


def test_build_report_from_traffic_with_webmaster():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
        webmaster={
            "sqi": 500,
            "searchable_pages_count": 5932,
            "excluded_pages_count": 1716,
            "site_problems": {},
        },
    )

    assert "ИКС 500" in text


def test_build_report_from_traffic_without_webmaster():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
    )

    assert "Индексация" not in text


def test_build_report_from_traffic_with_top_pages():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
        top_pages=[{"url": "https://neolombard.ru/catalog/", "pageviews": 443}],
    )

    assert "Топ страниц:" in text
    assert "https://neolombard.ru/catalog/ — 443" in text


def test_build_report_from_traffic_without_top_pages():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
    )

    assert "Топ страниц" not in text


def test_build_report_from_traffic_with_query_verdict():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
        query_verdict={
            "shows": 840,
            "verdict": "norm",
            "reason": "в пределах нормы",
        },
    )

    assert "Поисковая видимость: показов 840, норма — в пределах нормы" in text


def test_build_report_from_traffic_with_page_verdicts():
    text = build_report_from_traffic(
        period="2026-11-16 — 2026-11-22",
        current_traffic=[{"date": "2026-11-17", "visits": 120, "users": 90}],
        baseline_traffic=[{"date": "2026-11-10", "visits": 100, "users": 80}],
        history_visits=[100.0, 100.0, 100.0],
        active_events=[],
        technical_errors=[],
        min_volume=30,
        page_verdicts=[
            {
                "url": "https://neolombard.ru/catalog/",
                "pageviews": 207,
                "median": 320.0,
                "change_pct": -35.3,
                "verdict": "anomaly",
                "reason": "вне коридора без объяснения",
            }
        ],
    )

    assert (
        "https://neolombard.ru/catalog/ — просмотров 207, медиана 320, "
        "изменение -35.3%, аномалия — отклонение от обычного уровня"
    ) in text
