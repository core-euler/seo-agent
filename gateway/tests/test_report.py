from fastapi.testclient import TestClient

from app.main import app
from app.report import format_report

client = TestClient(app)


def test_report():
    response = client.get("/report")
    assert response.status_code == 200
    assert response.json()["report"] != ""


def test_format_report_full():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 120, "baseline_visits": 100, "change_pct": 20.0},
        "verdicts": [
            {"verdict": "anomaly", "reason": "вне коридора без объяснения"},
            {
                "verdict": "expected",
                "reason": "совпадает с событием",
                "events": ["акция", "остановка рекламы"],
            },
            {"verdict": "norm", "reason": "в пределах нормы"},
            {"verdict": "noise", "reason": "малый объём"},
        ],
        "technical_errors": ["404 на /old-page/", "дубль title"],
    }

    assert format_report(data) == (
        "Отчёт за 2026-11-16 — 2026-11-22\n"
        "\n"
        "Сводка трафика: визитов 120, было 100, изменение 20.0%\n"
        "Аномалии:\n"
        "- отклонение от обычного уровня\n"
        "Ожидаемые:\n"
        "- совпадает с событием: акция, остановка рекламы\n"
        "Норма: остальное в норме\n"
        "Технические ошибки:\n"
        "- 404 на /old-page/\n"
        "- дубль title"
    )


def test_format_report_without_anomalies_and_errors():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 80, "baseline_visits": 100, "change_pct": -20.0},
        "verdicts": [{"verdict": "norm", "reason": "в пределах нормы"}],
        "technical_errors": [],
    }

    assert format_report(data) == (
        "Отчёт за 2026-11-16 — 2026-11-22\n"
        "\n"
        "Сводка трафика: визитов 80, было 100, изменение -20.0%\n"
        "Аномалии:\n"
        "нет\n"
        "Ожидаемые:\n"
        "нет\n"
        "Норма: остальное в норме\n"
        "Технические ошибки:\n"
        "нет"
    )


def test_format_report_without_change():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 15, "baseline_visits": 0, "change_pct": None},
        "verdicts": [],
        "technical_errors": [],
    }

    report = format_report(data)

    assert "изменение не применимо" in report
    assert "0%" not in report


def test_format_report_with_webmaster():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "webmaster": {
            "sqi": 500,
            "searchable_pages_count": 5932,
            "excluded_pages_count": 1716,
            "site_problems": {},
        },
    }

    report = format_report(data)

    assert "Индексация: ИКС 500, страниц в поиске 5932, исключено 1716" in report
    assert "Проблемы площадки: нет" in report
    assert report.index("Индексация:") > report.index("Сводка трафика:")


def test_format_report_with_site_problems():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "webmaster": {
            "sqi": 500,
            "searchable_pages_count": 5932,
            "excluded_pages_count": 1716,
            "site_problems": {"critical": 2, "fatal": 1},
        },
    }

    assert "Проблемы площадки: critical 2, fatal 1" in format_report(data)


def test_format_report_without_webmaster():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
    }

    assert "Индексация" not in format_report(data)


def test_format_report_with_top_pages():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "top_pages": [
            {"url": "https://neolombard.ru/catalog/", "pageviews": 443},
            {"url": "https://neolombard.ru/", "pageviews": 210},
        ],
    }

    report = format_report(data)

    assert "Топ страниц:\nhttps://neolombard.ru/catalog/ — 443\nhttps://neolombard.ru/ — 210" in report
    assert report.index("Топ страниц:") > report.index("Сводка трафика:")


def test_format_report_top_pages_after_indexing():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "webmaster": {
            "sqi": 500,
            "searchable_pages_count": 5932,
            "excluded_pages_count": 1716,
            "site_problems": {},
        },
        "top_pages": [{"url": "https://neolombard.ru/", "pageviews": 210}],
    }

    report = format_report(data)

    assert report.index("Топ страниц:") > report.index("Индексация:")


def test_format_report_top_pages_empty():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "top_pages": [],
    }

    assert "Топ страниц:\nнет" in format_report(data)


def test_format_report_without_top_pages():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
    }

    assert "Топ страниц" not in format_report(data)


def test_format_report_with_query_verdict():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "query_verdict": {
            "shows": 840,
            "verdict": "anomaly",
            "reason": "вне коридора без объяснения",
        },
    }

    report = format_report(data)

    assert (
        "Поисковая видимость: показов 840, аномалия — "
        "отклонение от обычного уровня" in report
    )
    assert report.index("Поисковая видимость:") > report.index("Сводка трафика:")


def test_format_report_query_verdict_expected():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "query_verdict": {
            "shows": 840,
            "verdict": "expected",
            "reason": "совпадает с событием",
        },
    }

    assert (
        "Поисковая видимость: показов 840, ожидаемо — совпадает с событием"
        in format_report(data)
    )


def test_format_report_without_query_verdict():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
    }

    assert "Поисковая видимость" not in format_report(data)


PAGE_DECLINE = {
    "url": "https://neolombard.ru/catalog/",
    "pageviews": 207,
    "median": 320.0,
    "change_pct": -35.3,
    "verdict": "anomaly",
    "reason": "вне коридора без объяснения",
}
PAGE_DECLINE_LINE = (
    "https://neolombard.ru/catalog/ — просмотров 207, медиана 320, "
    "изменение -35.3%, аномалия — отклонение от обычного уровня"
)


def test_format_report_page_anomaly_once_in_anomalies():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "top_pages": [{"url": "https://neolombard.ru/catalog/", "pageviews": 207}],
        "page_verdicts": [PAGE_DECLINE],
    }

    report = format_report(data)

    assert report.count(PAGE_DECLINE_LINE) == 1
    assert f"Аномалии:\n- {PAGE_DECLINE_LINE}" in report
    assert "Просадки по страницам" not in report


def test_format_report_page_anomaly_after_traffic_anomaly():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [
            {"verdict": "anomaly", "reason": "вне коридора без объяснения"}
        ],
        "technical_errors": [],
        "page_verdicts": [PAGE_DECLINE],
    }

    report = format_report(data)

    assert "Аномалии:\n- отклонение от обычного уровня\n" in report
    assert f"- {PAGE_DECLINE_LINE}" in report


def test_format_report_page_expected_once_in_expected():
    page = {
        "url": "https://neolombard.ru/uslugi/",
        "pageviews": 90,
        "median": 100.0,
        "change_pct": -10.0,
        "verdict": "expected",
        "reason": "совпадает с событием",
    }
    line = (
        "https://neolombard.ru/uslugi/ — просмотров 90, медиана 100, "
        "изменение -10.0%, ожидаемо — совпадает с событием"
    )
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "page_verdicts": [page],
    }

    report = format_report(data)

    assert report.count(line) == 1
    assert f"Ожидаемые:\n- {line}" in report


def test_format_report_page_change_not_applicable():
    page = {
        "url": "https://neolombard.ru/new/",
        "pageviews": 15,
        "median": 0.0,
        "change_pct": None,
        "verdict": "anomaly",
        "reason": "вне коридора без объяснения",
    }
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "page_verdicts": [page],
    }

    assert "медиана 0, изменение не применимо, аномалия" in format_report(data)


def test_format_report_page_verdicts_empty():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
        "page_verdicts": [],
    }

    report = format_report(data)

    assert "Аномалии:\nнет" in report
    assert "Ожидаемые:\nнет" in report
    assert "Просадки по страницам" not in report


def test_format_report_without_page_verdicts():
    data = {
        "period": "2026-11-16 — 2026-11-22",
        "delta": {"current_visits": 100, "baseline_visits": 100, "change_pct": 0.0},
        "verdicts": [],
        "technical_errors": [],
    }

    assert "Просадки по страницам" not in format_report(data)
