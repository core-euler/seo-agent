from app.thresholds import within_corridor


def classify_deviation(
    value: float,
    median: float,
    std: float,
    active_events: list[dict],
    min_volume: int,
) -> dict:
    """Выносит вердикт по одному отклонению.

    Слои проверяются по порядку: объём ниже минимального — шум; значение в
    коридоре — норма; есть событие периода — ожидаемо, с перечнем типов
    событий; иначе аномалия. События попадают в ответ только при вердикте
    «ожидаемо».
    """
    if value < min_volume:
        return {"verdict": "noise", "reason": "малый объём"}
    if within_corridor(value, median, std):
        return {"verdict": "norm", "reason": "в пределах нормы"}
    if active_events:
        return {
            "verdict": "expected",
            "reason": "совпадает с событием",
            "events": [event.get("type") for event in active_events],
        }
    return {"verdict": "anomaly", "reason": "вне коридора без объяснения"}
