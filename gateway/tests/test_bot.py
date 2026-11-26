import pytest

from app.bot import handle_message, handle_webhook_event, normalize_command


def test_report_command():
    response = handle_message("отчёт")
    assert response != ""


@pytest.mark.parametrize("text", ["отчет", "Отчёт", " ОТЧЕТ ", "  отчет  "])
def test_report_command_variants(text):
    response = handle_message(text)

    assert "Не знаю" not in response


@pytest.mark.parametrize("text", ["справка", "СПРАВКА", " Справка "])
def test_help_command_variants(text):
    assert "отчёт" in handle_message(text)


def test_help_command():
    response = handle_message("справка")
    assert "отчёт" in response


def test_unknown_command():
    response = handle_message("бла-бла")
    assert "Не знаю" in response
    assert "отчёт" in response


def test_normalize_command():
    assert normalize_command("  ОТЧЁТ \n") == "отчет"
    assert normalize_command("Справка") == "справка"


def test_webhook_event_returns_raw_text():
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "справка", "DIALOG_ID": "27"}},
    }
    assert handle_webhook_event(payload) == ("27", "справка")


def test_webhook_event_ignores_other():
    payload = {"event": "ONIMBOTDELETE", "data": {}}
    assert handle_webhook_event(payload) is None
