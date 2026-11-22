from app.report import build_report


def handle_message(text: str) -> str:
    help_text = "Используй команды 'отчёт', 'справка'"

    if text == "отчёт":
        return build_report()
    if text == "справка":
        return help_text
    return "Не знаю такую команду\n" + help_text