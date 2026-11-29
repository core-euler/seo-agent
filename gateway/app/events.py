import json


class EventsError(Exception):
    """Ошибка чтения реестра событий."""


def load_events(path: str) -> list[dict]:
    """Читает реестр событий из JSON-файла.

    Файл содержит список событий. Нет файла или JSON не разбирается —
    EventsError.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise EventsError(f"реестр событий не найден: {path}") from exc
    except json.JSONDecodeError as exc:
        raise EventsError(f"реестр событий не разбирается: {exc}") from exc


def active_events(events: list[dict], date: str) -> list[dict]:
    """Возвращает события, действующие на дату.

    Событие действует с даты начала по дату окончания включительно. Без даты
    окончания — бессрочно, до закрытия. Даты в формате ГГГГ-ММ-ДД, сравнение
    строковое.
    """
    active = []
    for event in events:
        if event.get("start", "") > date:
            continue
        end = event.get("end")
        if end and date > end:
            continue
        active.append(event)
    return active
