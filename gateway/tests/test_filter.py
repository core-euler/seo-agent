from app.filter import classify_deviation


def test_classify_deviation_small_volume():
    result = classify_deviation(5.0, 100.0, 10.0, [], 30)

    assert result == {"verdict": "noise", "reason": "малый объём"}


def test_classify_deviation_within_corridor():
    result = classify_deviation(105.0, 100.0, 10.0, [], 30)

    assert result == {"verdict": "norm", "reason": "в пределах нормы"}


def test_classify_deviation_expected_with_events():
    events = [{"type": "акция"}, {"type": "остановка рекламы"}]

    result = classify_deviation(50.0, 100.0, 10.0, events, 30)

    assert result == {
        "verdict": "expected",
        "reason": "совпадает с событием",
        "events": ["акция", "остановка рекламы"],
    }


def test_classify_deviation_anomaly():
    result = classify_deviation(50.0, 100.0, 10.0, [], 30)

    assert result == {"verdict": "anomaly", "reason": "вне коридора без объяснения"}
