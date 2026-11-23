from app.deltas import compare_periods


def test_compare_periods_growth():
    current = [{"date": "2026-11-17", "visits": 70, "users": 50}, {"date": "2026-11-18", "visits": 50, "users": 40}]
    baseline = [{"date": "2026-11-10", "visits": 100, "users": 80}]

    assert compare_periods(current, baseline) == {
        "current_visits": 120,
        "baseline_visits": 100,
        "change_pct": 20.0,
    }


def test_compare_periods_fall():
    current = [{"date": "2026-11-17", "visits": 80, "users": 60}]
    baseline = [{"date": "2026-11-10", "visits": 100, "users": 80}]

    assert compare_periods(current, baseline) == {
        "current_visits": 80,
        "baseline_visits": 100,
        "change_pct": -20.0,
    }


def test_compare_periods_zero_baseline():
    current = [{"date": "2026-11-17", "visits": 15, "users": 10}]
    baseline = [{"date": "2026-11-10", "visits": 0, "users": 0}]

    assert compare_periods(current, baseline) == {
        "current_visits": 15,
        "baseline_visits": 0,
        "change_pct": None,
    }


def test_compare_periods_empty():
    assert compare_periods([], []) == {
        "current_visits": 0,
        "baseline_visits": 0,
        "change_pct": None,
    }
