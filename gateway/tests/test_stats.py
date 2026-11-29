import statistics

from app.stats import median, std_dev


def test_median_odd():
    assert median([3.0, 1.0, 2.0]) == 2.0


def test_median_even():
    assert median([1.0, 2.0, 3.0, 4.0]) == 2.5


def test_median_empty():
    assert median([]) == 0.0


def test_std_dev_known_set():
    values = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    assert std_dev(values) == statistics.stdev(values)


def test_std_dev_single_value():
    assert std_dev([42.0]) == 0.0


def test_std_dev_empty():
    assert std_dev([]) == 0.0
