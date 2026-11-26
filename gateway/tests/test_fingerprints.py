import json

import pytest

from app.fingerprints import FingerprintsError, load_fingerprints, save_fingerprints


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "fingerprints.json"
    data = {
        "https://neolombard.ru/": "abc",
        "https://neolombard.ru/contacts/": "def",
    }

    save_fingerprints(str(path), data)

    assert load_fingerprints(str(path)) == data


def test_load_missing_file(tmp_path):
    assert load_fingerprints(str(tmp_path / "absent.json")) == {}


def test_load_broken_json(tmp_path):
    path = tmp_path / "fingerprints.json"
    path.write_text("{не json", encoding="utf-8")

    with pytest.raises(FingerprintsError):
        load_fingerprints(str(path))


def test_save_writes_json(tmp_path):
    path = tmp_path / "fingerprints.json"

    save_fingerprints(str(path), {"a": "b"})

    assert json.loads(path.read_text(encoding="utf-8")) == {"a": "b"}
