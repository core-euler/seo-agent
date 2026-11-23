from app.bot import handle_webhook_event
from app.bitrix import send_message


def process_webhook(payload: dict, bot_id: int, client_id: str, transport=None) -> bool:
    """Обрабатывает входящее событие webhook.

    Для сообщения вызывает handle_webhook_event и отправляет ответ через
    send_message. Возвращает True, если ответ отправлен, иначе False.
    """
    result = handle_webhook_event(payload)
    if result is None:
        return False
    dialog_id, reply = result
    send_message(bot_id, client_id, dialog_id, reply, transport=transport)
    return True
