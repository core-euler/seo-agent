import httpx2

from app.config import settings

BASE_URL = "https://api-metrika.yandex.net"


class MetrikaError(Exception):
    """Ошибка обращения к API Яндекс.Метрики."""


def _get(path: str, params: dict | None, transport) -> dict:
    url = f"{BASE_URL}{path}"
    headers = {"Authorization": f"OAuth {settings.yandex_oauth_token}"}
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url, params=params, headers=headers)
    except httpx2.HTTPError as exc:
        raise MetrikaError(f"Метрика недоступна: {exc}") from exc
    if response.status_code != 200:
        raise MetrikaError(f"Метрика вернула статус {response.status_code}")
    return response.json()


def list_counters(transport=None) -> list[dict]:
    """Возвращает счётчики, доступные токену: id, название и адрес сайта."""
    data = _get("/management/v1/counters", None, transport)
    return [
        {"id": item.get("id"), "name": item.get("name"), "site": item.get("site")}
        for item in data.get("counters", [])
    ]


def get_daily_traffic(
    counter_id: int, date1: str, date2: str, transport=None
) -> list[dict]:
    """Возвращает визиты и посетителей по дням за период включительно.

    Строки идут в порядке ответа Метрики; числа приводятся к целым.
    """
    params = {
        "ids": counter_id,
        "metrics": "ym:s:visits,ym:s:users",
        "dimensions": "ym:s:date",
        "date1": date1,
        "date2": date2,
        "limit": 10000,
    }
    data = _get("/stat/v1/data", params, transport)
    rows = []
    for item in data.get("data", []):
        dimensions = item.get("dimensions") or []
        metrics = item.get("metrics") or []
        rows.append(
            {
                "date": dimensions[0].get("name") if dimensions else "",
                "visits": int(metrics[0]),
                "users": int(metrics[1]),
            }
        )
    return rows
