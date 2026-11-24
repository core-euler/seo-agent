def build_report():
    return "Отчёт за период: данные появятся позже"


def _items(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines) if lines else "нет"


def format_report(data: dict) -> str:
    """Собирает текст отчёта для чата: сводка, аномалии, ожидаемые, норма,
    технические ошибки. Пустые разделы помечаются словом «нет».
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
    return "\n".join(
        [
            f"Отчёт за {data['period']}",
            "",
            "Сводка трафика: визитов {}, было {}, изменение {}".format(
                delta["current_visits"], delta["baseline_visits"], change
            ),
            "Аномалии:",
            _items(anomalies),
            "Ожидаемые:",
            _items(expected),
            "Норма: остальное в норме",
            "Технические ошибки:",
            _items(data["technical_errors"]),
        ]
    )