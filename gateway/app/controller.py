from app.deltas import compare_periods
from app.filter import classify_deviation
from app.report import format_report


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
