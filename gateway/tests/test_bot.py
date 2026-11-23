from app.bot import handle_message, process_events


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


def test_process_events_empty():
    assert process_events([]) == []


def test_process_events_replies_to_message():
    events = [
        {
            "type": "ONIMBOTV2MESSAGEADD",
            "data": {
                "message": {"text": "справка"},
                "chat": {"dialogId": "123"},
            },
        }
    ]
    replies = process_events(events)
    assert replies == [("123", handle_message("справка"))]


def test_process_events_ignores_other_types():
    events = [
        {"type": "ONIMBOTV2BOTDELETE", "data": {}},
        {
            "type": "ONIMBOTV2MESSAGEADD",
            "data": {"message": {"text": "отчёт"}, "chat": {"dialogId": "45"}},
        },
    ]
    replies = process_events(events)
    assert len(replies) == 1
    assert replies[0][0] == "45"
