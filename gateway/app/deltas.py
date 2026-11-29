def _sum_visits(rows: list[dict]) -> int:
    return sum(int(row.get("visits") or 0) for row in rows)


def compare_periods(current: list[dict], baseline: list[dict]) -> dict:
    """Сравнивает визиты двух периодов.

    На входе строки по дням с полем visits. Возвращает суммы визитов и
    изменение в процентах с одним знаком после запятой; при нулевой базе
    изменение не определено и равно None.
    """
    current_visits = _sum_visits(current)
    baseline_visits = _sum_visits(baseline)
    if baseline_visits == 0:
        change_pct = None
    else:
        change_pct = round(
            (current_visits - baseline_visits) / baseline_visits * 100, 1
        )
    return {
        "current_visits": current_visits,
        "baseline_visits": baseline_visits,
        "change_pct": change_pct,
    }
