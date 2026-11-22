from app.bot import handle_message


def test_report_command():
    response = handle_message("отчёт")
    assert response != ""


def test_help_command():
    response = handle_message("справка")
    assert "отчёт" in response  # в списке команд упомянута команда отчёта


def test_unknown_command():
    response = handle_message("бла-бла")
    assert "Не знаю" in response
    assert "отчёт" in response  # подсказка тоже показывает команды