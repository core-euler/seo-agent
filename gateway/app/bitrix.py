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
    url = f"{settings.bitrix_webhook_url}{method}"
    client = httpx2.Client(transport=transport) if transport else httpx2.Client()
    response = client.post(url, json=params)
    data = response.json()

    if "error" in data:
        raise BitrixError(data["error"], data.get("error_description", ""))
    return data["result"]


def register_bot(code: str, bot_token: str, name: str, transport=None) -> int:
    """Регистрирует бота методом imbot.v2.Bot.register.

    В fields уходят: code (технический код, латиницей), botToken (секрет,
    не длиннее 40 символов), type="bot", eventMode="fetch", properties.name
    (отображаемое имя в чате).
    eventMode="fetch" — события забираем опросом, публичный URL не нужен.

    Возвращает botId (result.bot.id) для всех последующих вызовов.
    """
    result = call(
        "imbot.v2.Bot.register",
        {
            "fields": {
                "code": code,
                "botToken": bot_token,
                "type": "bot",
                "eventMode": "fetch",
                "properties": {"name": name},
            }
        },
        transport=transport,
    )
    return result["bot"]["id"]


def get_events(bot_id: int, bot_token: str, offset: int = 0, limit: int = 50, transport=None) -> dict:
    """Забирает события бота методом imbot.v2.Event.get.

    fetch-режим: события копятся на стороне Битрикс24, приложение забирает
    их само — обработчик и публичный URL не нужны.
    Параметры: botId, botToken, offset, limit.
    offset подтверждает события с ID меньше указанного — передаётся
    nextOffset из предыдущего ответа. Первый вызов — без offset (0).
    Возвращает result целиком: events, nextOffset, hasMore.
    """
    return call(
        "imbot.v2.Event.get",
        {"botId": bot_id, "botToken": bot_token, "offset": offset, "limit": limit},
        transport=transport,
    )


def send_message(bot_id: int, bot_token: str, dialog_id: str, text: str, transport=None) -> dict:
    """Отправляет сообщение в диалог методом imbot.v2.Chat.Message.send.

    Параметры: botId, botToken, dialogId, fields.message.
    dialogId: для личного чата — id собеседника, для группового — "chatN".
    Возвращает result (внутри messageId).
    """
    return call(
        "imbot.v2.Chat.Message.send",
        {
            "botId": bot_id,
            "botToken": bot_token,
            "dialogId": dialog_id,
            "fields": {"message": text},
        },
        transport=transport,
    )