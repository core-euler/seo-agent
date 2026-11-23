from app.report import build_report


def handle_message(text: str) -> str:
    help_text = "Используй команды 'отчёт', 'справка'"

    if text == "отчёт":
        return build_report()
    if text == "справка":
        return help_text
    return "Не знаю такую команду\n" + help_text


def process_events(events: list[dict]) -> list[tuple[str, str]]:
    """Разбирает события бота и формирует ответы.

    Из событий типа ONIMBOTV2MESSAGEADD достаёт текст сообщения и dialogId,
    прогоняет текст через handle_message и собирает пары (dialogId, ответ).
    События других типов игнорируются.
    """
    replies = []
    for event in events:
        if event.get("type") != "ONIMBOTV2MESSAGEADD":
            continue
        data = event.get("data", {})
        text = data.get("message", {}).get("text", "")
        dialog_id = data.get("chat", {}).get("dialogId", "")
        replies.append((dialog_id, handle_message(text)))
    return replies