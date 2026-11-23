from app.storage import read_bot_id, write_bot_id


def test_write_and_read_bot_id(tmp_path):
    state = tmp_path / "state.json"
    write_bot_id(state, 1529)
    assert read_bot_id(state) == 1529


def test_read_bot_id_missing_file(tmp_path):
    assert read_bot_id(tmp_path / "absent.json") is None
