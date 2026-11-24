from app.controller import run_report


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
    assert "- вне коридора без объяснения" in text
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
