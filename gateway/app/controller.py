from app.deltas import compare_periods
from app.filter import classify_deviation
from app.report import format_report
from app.stats import median as history_median
from app.stats import std_dev


def run_report(
    period: str,
    current_traffic: list[dict],
    baseline_traffic: list[dict],
    active_events: list[dict],
    median: float,
    std: float,
    min_volume: int,
    technical_errors: list[str],
) -> str:
    """Собирает один прогон: сравнение периодов, вердикт, текст отчёта.

    Вердикт выносится по визитам текущего периода. Возвращает готовый текст
    для чата.
    """
    delta = compare_periods(current_traffic, baseline_traffic)
    verdict = classify_deviation(
        delta["current_visits"], median, std, active_events, min_volume
    )
    return format_report(
        {
            "period": period,
            "delta": delta,
            "verdicts": [verdict],
            "technical_errors": technical_errors,
        }
    )


def build_report_from_traffic(
    period: str,
    current_traffic: list[dict],
    baseline_traffic: list[dict],
    history_visits: list[float],
    active_events: list[dict],
    technical_errors: list[str],
    min_volume: int,
) -> str:
    """Собирает отчёт, вычисляя норму из истории визитов.

    Медиана и стандартное отклонение считаются по ряду истории, затем прогон
    идёт обычным порядком. Пустая история даёт нулевую норму и не мешает
    собрать отчёт.
    """
    return run_report(
        period=period,
        current_traffic=current_traffic,
        baseline_traffic=baseline_traffic,
        active_events=active_events,
        median=history_median(history_visits),
        std=std_dev(history_visits),
        min_volume=min_volume,
        technical_errors=technical_errors,
    )
