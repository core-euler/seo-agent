import json

import pytest

from app.events import EventsError, active_events, load_events


def test_load_events_reads_file(tmp_path):
    path = tmp_path / "events.json"
    path.write_text(
        json.dumps(
            [
                {
                    "start": "2026-11-01",
                    "end": "2026-11-10",
                    "type": "promo",
                    "section": "/uslugi/",
                }
            ]
        ),
        encoding="utf-8",
    )

    assert load_events(str(path)) == [
        {
            "start": "2026-11-01",
            "end": "2026-11-10",
            "type": "promo",
            "section": "/uslugi/",
        }
    ]


def test_load_events_missing_file(tmp_path):
    with pytest.raises(EventsError):
        load_events(str(tmp_path / "absent.json"))


def test_load_events_invalid_json(tmp_path):
    path = tmp_path / "events.json"
    path.write_text("{не json", encoding="utf-8")

    with pytest.raises(EventsError):
        load_events(str(path))


def test_active_events_with_end():
    events = [{"start": "2026-11-10", "end": "2026-11-20", "type": "promo"}]

    assert active_events(events, "2026-11-15") == events
    assert active_events(events, "2026-11-10") == events
    assert active_events(events, "2026-11-20") == events
    assert active_events(events, "2026-11-09") == []
    assert active_events(events, "2026-11-21") == []


def test_active_events_without_end():
    events = [{"start": "2026-11-10", "type": "ads_off"}]

    assert active_events(events, "2027-05-01") == events
    assert active_events(events, "2026-11-09") == []


def test_active_events_empty_list():
    assert active_events([], "2026-11-15") == []
