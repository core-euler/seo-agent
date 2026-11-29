import pytest

from app.config import settings
from app.thresholds import meets_minimum_volume, within_corridor


def test_within_corridor_inside():
    assert within_corridor(105.0, 100.0, 10.0) is True


def test_within_corridor_outside():
    assert within_corridor(121.0, 100.0, 10.0) is False


def test_within_corridor_on_upper_boundary():
    assert within_corridor(120.0, 100.0, 10.0) is True


def test_within_corridor_on_lower_boundary():
    assert within_corridor(80.0, 100.0, 10.0) is True


def test_within_corridor_uses_settings_sigma(monkeypatch):
    monkeypatch.setattr(settings, "corridor_sigma", 1.0)
    assert within_corridor(115.0, 100.0, 10.0) is False


@pytest.mark.parametrize("value", [30, 31, 100])
def test_meets_minimum_volume_at_or_above(value):
    assert meets_minimum_volume(value) is True


def test_meets_minimum_volume_below():
    assert meets_minimum_volume(29) is False


def test_meets_minimum_volume_explicit_threshold():
    assert meets_minimum_volume(5, min_volume=5) is True
    assert meets_minimum_volume(4, min_volume=5) is False


def test_meets_minimum_volume_uses_settings(monkeypatch):
    monkeypatch.setattr(settings, "min_volume", 50)
    assert meets_minimum_volume(30) is False
