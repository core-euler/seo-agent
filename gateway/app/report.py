def build_report():
    return "Отчёт за период: данные появятся позже"


VERDICTS = {
    "norm": "норма",
    "expected": "ожидаемо",
    "anomaly": "аномалия",
    "noise": "шум",
}

REASONS = {
    "вне коридора без объяснения": "отклонение от обычного уровня",
}


def _verdict(verdict: str) -> str:
    return VERDICTS.get(verdict, verdict)


def _reason(reason: str) -> str:
    return REASONS.get(reason, reason)


def _items(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines) if lines else "нет"


def _indexing(webmaster: dict) -> list[str]:
    problems = webmaster.get("site_problems") or {}
    if problems:
        listed = ", ".join(f"{key} {value}" for key, value in problems.items())
    else:
        listed = "нет"
    return [
        "Индексация: ИКС {}, страниц в поиске {}, исключено {}".format(
            webmaster.get("sqi"),
            webmaster.get("searchable_pages_count"),
            webmaster.get("excluded_pages_count"),
        ),
        f"Проблемы площадки: {listed}",
    ]


def _page_line(item: dict) -> str:
    if item.get("change_pct") is None:
        change = "изменение не применимо"
    else:
        change = f"изменение {item['change_pct']}%"
    return "{} — просмотров {}, медиана {}, {}, {} — {}".format(
        item["url"],
        item["pageviews"],
        f"{item.get('median', 0):g}",
        change,
        _verdict(item["verdict"]),
        _reason(item["reason"]),
    )


def format_report(data: dict) -> str:
    """Собирает текст отчёта для чата: сводка, аномалии, ожидаемые, норма,
    технические ошибки. Вердикты и причины выводятся по-русски. Пустые
    разделы помечаются словом «нет». Разделы индексации, топа страниц,
    поисковой видимости и просадок по страницам выводятся, если переданы их
    данные; просадки по страницам дублируются в аномалиях и ожидаемых.
    """
    delta = data["delta"]
    if delta["change_pct"] is None:
        change = "не применимо"
    else:
        change = f"{delta['change_pct']}%"
    page_verdicts = data.get("page_verdicts") or []
    anomalies = [
        _reason(item["reason"])
        for item in data["verdicts"]
        if item["verdict"] == "anomaly"
    ]
    anomalies += [_page_line(item) for item in page_verdicts if item["verdict"] == "anomaly"]
    expected = [
        (
            f"{_reason(item['reason'])}: {', '.join(item['events'])}"
            if item.get("events")
            else _reason(item["reason"])
        )
        for item in data["verdicts"]
        if item["verdict"] == "expected"
    ]
    expected += [
        _page_line(item) for item in page_verdicts if item["verdict"] == "expected"
    ]
    lines = [
        f"Отчёт за {data['period']}",
        "",
        "Сводка трафика: визитов {}, было {}, изменение {}".format(
            delta["current_visits"], delta["baseline_visits"], change
        ),
    ]
    query_verdict = data.get("query_verdict")
    if query_verdict is not None:
        lines.append(
            "Поисковая видимость: показов {}, {} — {}".format(
                query_verdict["shows"],
                _verdict(query_verdict["verdict"]),
                _reason(query_verdict["reason"]),
            )
        )
    webmaster = data.get("webmaster")
    if webmaster is not None:
        lines.extend(_indexing(webmaster))
    top_pages = data.get("top_pages")
    if top_pages is not None:
        lines.append("Топ страниц:")
        if top_pages:
            lines.extend(
                f"{item['url']} — {item['pageviews']}" for item in top_pages
            )
        else:
            lines.append("нет")
    if data.get("page_verdicts") is not None:
        lines.append("Просадки по страницам:")
        if page_verdicts:
            lines.extend(_page_line(item) for item in page_verdicts)
        else:
            lines.append("нет")
    lines.extend(
        [
            "Аномалии:",
            _items(anomalies),
            "Ожидаемые:",
            _items(expected),
            "Норма: остальное в норме",
            "Технические ошибки:",
            _items(data["technical_errors"]),
        ]
    )
    return "\n".join(lines)
