import httpx2

from app.config import settings

BASE_URL = "https://api.webmaster.yandex.net/v4"


class WebmasterError(Exception):
    """Ошибка обращения к API Яндекс.Вебмастера."""


def _get(path: str, params, transport) -> dict:
    url = f"{BASE_URL}{path}"
    token = settings.yandex_oauth_token.get_secret_value()
    headers = {"Authorization": f"OAuth {token}"}
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    try:
        response = client.get(url, params=params, headers=headers)
    except httpx2.HTTPError as exc:
        raise WebmasterError(f"Вебмастер недоступен: {exc}") from exc
    if response.status_code != 200:
        raise WebmasterError(f"Вебмастер вернул статус {response.status_code}")
    return response.json()


def get_user_id(transport=None) -> int:
    """Возвращает идентификатор пользователя, которому принадлежит токен."""
    return _get("/user/", None, transport)["user_id"]


def list_hosts(user_id: int, transport=None) -> list[dict]:
    """Возвращает сайты пользователя: идентификатор хоста и адрес."""
    data = _get(f"/user/{user_id}/hosts/", None, transport)
    return [
        {"host_id": item.get("host_id"), "url": item.get("unicode_host_url")}
        for item in data.get("hosts", [])
    ]


def get_host_summary(user_id: int, host_id: str, transport=None) -> dict:
    """Возвращает сводку по сайту: ИКС, число страниц в поиске и исключённых,
    проблемы площадки.
    """
    data = _get(f"/user/{user_id}/hosts/{host_id}/summary/", None, transport)
    return {
        "sqi": data.get("sqi"),
        "searchable_pages_count": data.get("searchable_pages_count"),
        "excluded_pages_count": data.get("excluded_pages_count"),
        "site_problems": data.get("site_problems"),
    }


def get_popular_queries(
    user_id: int,
    host_id: str,
    date1: str,
    date2: str,
    limit: int = 500,
    transport=None,
) -> list[dict]:
    """Возвращает популярные поисковые запросы с показами и кликами.

    Сортировка по показам, все устройства. Показатель, которого нет в ответе,
    считается нулём.
    """
    params = [
        ("query_indicator", "TOTAL_SHOWS"),
        ("query_indicator", "TOTAL_CLICKS"),
        ("device_type_indicator", "ALL"),
        ("order_by", "TOTAL_SHOWS"),
        ("date1", date1),
        ("date2", date2),
        ("limit", limit),
    ]
    data = _get(
        f"/user/{user_id}/hosts/{host_id}/search-queries/popular/", params, transport
    )
    rows = []
    for item in data.get("queries", []):
        indicators = item.get("indicators") or {}
        rows.append(
            {
                "query": item.get("query_text"),
                "shows": int(indicators.get("TOTAL_SHOWS") or 0),
                "clicks": int(indicators.get("TOTAL_CLICKS") or 0),
            }
        )
    return rows


def get_query_history(
    user_id: int, host_id: str, date_from: str, date_to: str, transport=None
) -> dict:
    """Возвращает дневную историю показов и кликов по запросам.

    Значения приходят по двум показателям. Дата обрезается до дня, число
    приводится к целому. Показателя нет в ответе — соответствующий список
    пустой.
    """
    params = [
        ("query_indicator", "TOTAL_SHOWS"),
        ("query_indicator", "TOTAL_CLICKS"),
        ("date_from", date_from),
        ("date_to", date_to),
    ]
    data = _get(
        f"/user/{user_id}/hosts/{host_id}/search-queries/all/history",
        params,
        transport,
    )
    indicators = data.get("indicators") or {}
    return {
        "shows": _daily_values(indicators.get("TOTAL_SHOWS")),
        "clicks": _daily_values(indicators.get("TOTAL_CLICKS")),
    }


def _daily_values(points) -> list[dict]:
    return [
        {"date": str(point.get("date", ""))[:10], "value": int(point.get("value") or 0)}
        for point in (points or [])
    ]
