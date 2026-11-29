from app.report import build_report


def normalize_command(text: str) -> str:
    """Приводит команду к виду для сравнения.

    Убирает пробелы по краям, опускает регистр и заменяет «ё» на «е».
    """
    return text.strip().lower().replace("ё", "е")


def handle_message(text: str) -> str:
    help_text = "Используй команды 'отчёт', 'справка'"
    command = normalize_command(text)

    if command == "отчет":
        return build_report()
    if command == "справка":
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
