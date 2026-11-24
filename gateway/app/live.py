from datetime import date, timedelta

from app import metrika, periods, stats, webmaster
from app.controller import build_report_from_traffic
from app.events import EventsError, active_events, load_events
from app.scanner import scan_site


def _period_visits(rows: list[dict]) -> float:
    return float(sum(int(row.get("visits") or 0) for row in rows))


def build_live_report(
    counter_id: int,
    anchor: str,
    events_path: str,
    sitemap_url: str,
    host_id: str,
    min_volume: int,
    years: int = 3,
    transport=None,
) -> str:
    """Собирает отчёт по живым данным Метрики и Вебмастера.

    Текущий период — семь дней по anchor включительно, базовый — семь дней
    перед ним. История — та же неделя за прошлые годы. Реестр читается с
    диска; если файла нет или он не разбирается, события считаются пустыми.
    Технические ошибки берутся из обхода страниц sitemap. Сетевые ошибки
    Метрики и Вебмастера не перехватываются.
    """
    anchor_date = date.fromisoformat(anchor)
    current_start = (anchor_date - timedelta(days=6)).isoformat()
    baseline_start = (anchor_date - timedelta(days=13)).isoformat()
    baseline_end = (anchor_date - timedelta(days=7)).isoformat()

    current = metrika.get_daily_traffic(
        counter_id, current_start, anchor, transport=transport
    )
    top_pages = metrika.get_top_pages(
        counter_id, current_start, anchor, transport=transport
    )
    baseline = metrika.get_daily_traffic(
        counter_id, baseline_start, baseline_end, transport=transport
    )

    history_visits = []
    for period in periods.same_week_previous_years(anchor, years):
        rows = metrika.get_daily_traffic(
            counter_id, period["date1"], period["date2"], transport=transport
        )
        history_visits.append(_period_visits(rows))

    try:
        events = active_events(load_events(events_path), anchor)
    except EventsError:
        events = []

    user_id = webmaster.get_user_id(transport=transport)
    indexing = webmaster.get_host_summary(user_id, host_id, transport=transport)

    return build_report_from_traffic(
        period=f"{current_start} — {anchor}",
        current_traffic=current,
        baseline_traffic=baseline,
        history_visits=history_visits,
        active_events=events,
        technical_errors=scan_site(sitemap_url, transport=transport),
        min_volume=min_volume,
        webmaster=indexing,
        top_pages=top_pages,
    )
