import httpx2

from app.config import settings


class BitrixError(Exception):
    def __init__(self, code: str, description: str = ""):
        self.code = code
        self.description = description
        super().__init__(f"{code}: {description}")


def call(method: str, params: dict, transport=None) -> dict:
    """Вызывает метод REST Битрикс24 через входящий вебхук.

    Запрос: POST на адрес {bitrix_webhook_url}{method}, тело — JSON из params.
    Ответ Битрикса — единая обёртка:
    успех: {"result": ..., "time": ...};
    ошибка: {"error": "КОД", "error_description": "текст"}.

    Возвращает поле result. При наличии error бросает BitrixError.
    """
    webhook_url = settings.bitrix_webhook_url.get_secret_value()
    url = f"{webhook_url.rstrip('/')}/{method}"
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    response = client.post(url, json=params)
    data = response.json()
    if "error" in data:
        raise BitrixError(data["error"], data.get("error_description", ""))
    return data["result"]


def register_bot(code: str, name: str, client_id: str, event_handler: str, transport=None) -> int:
    """Регистрирует чат-бота устаревшим методом imbot.register (webhook-режим).

    Параметры: CODE (уникальный код), TYPE="B", EVENT_HANDLER (URL приёма
    событий), CLIENT_ID (ключ вебхука, нужен во всех следующих вызовах),
    PROPERTIES.NAME.
    Возвращает id бота (result).
    """
    result = call(
        "imbot.register",
        {
            "CODE": code,
            "TYPE": "B",
            "EVENT_HANDLER": event_handler,
            "CLIENT_ID": client_id,
            "PROPERTIES": {"NAME": name},
        },
        transport=transport,
    )
    return int(result)


def send_message(bot_id: int, client_id: str, dialog_id: str, text: str, transport=None) -> dict:
    """Отправляет сообщение от бота устаревшим методом imbot.message.add.

    Параметры: BOT_ID, DIALOG_ID (id пользователя или chatN), MESSAGE,
    CLIENT_ID (тот же, что при регистрации).
    Возвращает result (id сообщения).
    """
    return call(
        "imbot.message.add",
        {
            "BOT_ID": bot_id,
            "DIALOG_ID": dialog_id,
            "MESSAGE": text,
            "CLIENT_ID": client_id,
        },
        transport=transport,
    )
