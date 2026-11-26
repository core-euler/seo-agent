from datetime import date, timedelta

from app import metrika, periods, stats, webmaster
from app.config import settings
from app.controller import build_report_from_traffic
from app.events import EventsError, active_events, load_events
from app.filter import classify_deviation
from app.scanner import scan_site


def _period_visits(rows: list[dict]) -> float:
    return float(sum(int(row.get("visits") or 0) for row in rows))


def _shows_total(history: dict) -> int:
    return sum(int(point.get("value") or 0) for point in history.get("shows", []))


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
    Технические ошибки берутся из обхода страниц sitemap. Показы Вебмастера
    и просмотры страниц сравниваются с той же неделей прошлых лет; страницы
    без истории пропускаются. Недоступный Вебмастер и сканер не валят отчёт:
    их разделы просто не попадают в текст. Сетевые ошибки Метрики
    пробрасываются — без трафика отчёт не собрать.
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
    previous_periods = periods.same_week_previous_years(anchor, years)
    for period in previous_periods:
        rows = metrika.get_daily_traffic(
            counter_id, period["date1"], period["date2"], transport=transport
        )
        history_visits.append(_period_visits(rows))

    try:
        events = active_events(load_events(events_path), anchor)
    except EventsError:
        events = []

    indexing = None
    query_verdict = None
    try:
        user_id = webmaster.get_user_id(transport=transport)
        indexing = webmaster.get_host_summary(user_id, host_id, transport=transport)

        current_shows = _shows_total(
            webmaster.get_query_history(
                user_id, host_id, current_start, anchor, transport=transport
            )
        )
        history_shows = []
        for period in previous_periods:
            history_shows.append(
                _shows_total(
                    webmaster.get_query_history(
                        user_id,
                        host_id,
                        period["date1"],
                        period["date2"],
                        transport=transport,
                    )
                )
            )
        shows_verdict = classify_deviation(
            current_shows,
            stats.median(history_shows),
            stats.std_dev(history_shows),
            events,
            min_volume,
        )
        query_verdict = {
            "shows": current_shows,
            "verdict": shows_verdict["verdict"],
            "reason": shows_verdict["reason"],
        }
    except Exception as exc:
        print("Вебмастер недоступен, разделы пропущены:", exc)

    history_views = []
    for period in previous_periods:
        rows = metrika.get_top_pages(
            counter_id,
            period["date1"],
            period["date2"],
            limit=200,
            transport=transport,
        )
        history_views.append({row["url"]: row["pageviews"] for row in rows})

    page_verdicts = []
    for page in top_pages:
        views = [
            views_by_url[page["url"]]
            for views_by_url in history_views
            if page["url"] in views_by_url
        ]
        if not views:
            continue
        median = stats.median(views)
        verdict = classify_deviation(
            page["pageviews"], median, stats.std_dev(views), events, min_volume
        )
        if verdict["verdict"] in ("anomaly", "expected"):
            page_verdicts.append(
                {
                    "url": page["url"],
                    "pageviews": page["pageviews"],
                    "median": median,
                    "change_pct": (
                        round((page["pageviews"] - median) / median * 100, 1)
                        if median
                        else None
                    ),
                    "verdict": verdict["verdict"],
                    "reason": verdict["reason"],
                }
            )

    try:
        technical_errors = scan_site(
            sitemap_url, transport=transport, limit=settings.scan_limit
        )
    except Exception as exc:
        print("Сканер недоступен, техошибки пропущены:", exc)
        technical_errors = []

    return build_report_from_traffic(
        period=f"{current_start} — {anchor}",
        current_traffic=current,
        baseline_traffic=baseline,
        history_visits=history_visits,
        active_events=events,
        technical_errors=technical_errors,
        min_volume=min_volume,
        webmaster=indexing,
        top_pages=top_pages,
        query_verdict=query_verdict,
        page_verdicts=page_verdicts,
    )
