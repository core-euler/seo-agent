def build_report():
    return "Отчёт за период: данные появятся позже"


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


def format_report(data: dict) -> str:
    """Собирает текст отчёта для чата: сводка, аномалии, ожидаемые, норма,
    технические ошибки. Пустые разделы помечаются словом «нет». Разделы
    индексации, топа страниц, поисковой видимости и просадок по страницам
    выводятся, если переданы их данные.
    """
    delta = data["delta"]
    if delta["change_pct"] is None:
        change = "не применимо"
    else:
        change = f"{delta['change_pct']}%"
    anomalies = [
        item["reason"] for item in data["verdicts"] if item["verdict"] == "anomaly"
    ]
    expected = [
        (
            f"{item['reason']}: {', '.join(item['events'])}"
            if item.get("events")
            else item["reason"]
        )
        for item in data["verdicts"]
        if item["verdict"] == "expected"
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
                query_verdict["verdict"],
                query_verdict["reason"],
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
    page_verdicts = data.get("page_verdicts")
    if page_verdicts is not None:
        lines.append("Просадки по страницам:")
        if page_verdicts:
            lines.extend(
                "{} — просмотров {}, {} — {}".format(
                    item["url"],
                    item["pageviews"],
                    item["verdict"],
                    item["reason"],
                )
                for item in page_verdicts
            )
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