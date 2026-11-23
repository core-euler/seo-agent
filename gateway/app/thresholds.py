from app.config import settings


def within_corridor(value: float, median: float, std: float, sigma: float | None = None) -> bool:
    """Проверяет, лежит ли значение в коридоре median ± sigma*std.

    sigma не передан — берётся ширина коридора из настроек. Граница входит
    в коридор.
    """
    if sigma is None:
        sigma = settings.corridor_sigma
    return abs(value - median) <= sigma * std


def meets_minimum_volume(value: int, min_volume: int | None = None) -> bool:
    """Проверяет, что объём не ниже минимального: значение на пороге проходит.

    min_volume не передан — берётся порог из настроек.
    """
    if min_volume is None:
        min_volume = settings.min_volume
    return value >= min_volume
