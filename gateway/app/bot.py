from app.report import build_report


def handle_message(text: str) -> str:
    help_text = "Используй команды 'отчёт', 'справка'"

    if text == "отчёт":
        return build_report()
    if text == "справка":
        return help_text
    return "Не знаю такую команду\n" + help_text


def handle_webhook_event(payload: dict) -> tuple[str, str] | None:
    """Разбирает входящее событие webhook Битрикс24.

    Для события ONIMBOTMESSAGEADD достаёт текст и dialogId из data.PARAMS и
    возвращает пару (dialogId, текст сообщения). Для остальных событий
    возвращает None.
    """
    if payload.get("event") != "ONIMBOTMESSAGEADD":
        return None
    params = payload.get("data", {}).get("PARAMS", {})
    text = params.get("MESSAGE", "")
    dialog_id = params.get("DIALOG_ID", "")
    return dialog_id, text
