from app.bitrix import get_events, send_message
from app.bot import process_events


def poll_once(bot_id: int, bot_token: str, offset: int = 0, transport=None) -> int:
    """Одна итерация опроса очереди бота.

    Забирает события начиная с offset, отвечает на сообщения через
    handle_message и возвращает новый nextOffset для следующего вызова.
    События подтверждаются в Битриксе только при следующем вызове, когда
    возвращённый nextOffset передаётся как offset, — необработанные события
    не теряются.
    """
    result = get_events(bot_id, bot_token, offset=offset, transport=transport)
    for dialog_id, reply in process_events(result["events"]):
        send_message(bot_id, bot_token, dialog_id, reply, transport=transport)
    return result["nextOffset"]
