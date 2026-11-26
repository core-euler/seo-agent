from datetime import date

from app import live
from app.bitrix import send_message
from app.bot import handle_message, handle_webhook_event, normalize_command
from app.config import settings


def process_webhook(payload: dict, bot_id: int, client_id: str, transport=None) -> bool:
    """Обрабатывает входящее событие webhook.

    Команда «отчёт» собирает отчёт по живым данным за неделю по сегодняшний
    день, остальные команды обслуживает простой обработчик. Ответ уходит в
    чат через send_message. Возвращает True, если ответ отправлен, иначе False.
    """
    result = handle_webhook_event(payload)
    if result is None:
        return False
    dialog_id, text = result
    if normalize_command(text) == "отчет":
        try:
            reply = live.build_live_report(
                settings.metrika_counter_id,
                date.today().isoformat(),
                settings.events_path,
                settings.sitemap_url,
                settings.webmaster_host_id,
                settings.min_volume,
                transport=transport,
            )
        except Exception as exc:
            print("Не удалось собрать отчёт:", exc)
            reply = (
                f"Не удалось собрать отчёт: {exc}. Попробуйте позже."
            )
    else:
        reply = handle_message(text)
    send_message(bot_id, client_id, dialog_id, reply, transport=transport)
    return True
