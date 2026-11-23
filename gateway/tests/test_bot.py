from app.bot import handle_message, handle_webhook_event


def test_report_command():
    response = handle_message("отчёт")
    assert response != ""


def test_help_command():
    response = handle_message("справка")
    assert "отчёт" in response


def test_unknown_command():
    response = handle_message("бла-бла")
    assert "Не знаю" in response
    assert "отчёт" in response


def test_webhook_event_replies():
    payload = {
        "event": "ONIMBOTMESSAGEADD",
        "data": {"PARAMS": {"MESSAGE": "справка", "DIALOG_ID": "27"}},
    }
    assert handle_webhook_event(payload) == ("27", handle_message("справка"))


def test_webhook_event_ignores_other():
    payload = {"event": "ONIMBOTDELETE", "data": {}}
    assert handle_webhook_event(payload) is None
