import statistics


def median(values: list[float]) -> float:
    """Медиана ряда. Пустой ряд — ноль."""
    if not values:
        return 0.0
    return float(statistics.median(values))


def std_dev(values: list[float]) -> float:
    """Выборочное стандартное отклонение.

    Меньше двух значений — ноль: разброс по одному значению не считается.
    """
    if len(values) < 2:
        return 0.0
    return float(statistics.stdev(values))
