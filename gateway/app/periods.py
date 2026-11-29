from datetime import date, timedelta


def same_week_previous_years(anchor: str, years: int) -> list[dict]:
    """Возвращает ту же календарную неделю за прошлые годы.

    У опорной даты берётся номер ISO-недели и её год. Для каждого прошлого
    года находится эта же неделя и отдаётся её понедельник и воскресенье.
    Годы идут от ближайшего к дальнему.
    """
    iso = date.fromisoformat(anchor).isocalendar()
    periods = []
    for offset in range(1, years + 1):
        year = iso.year - offset
        monday = date.fromisocalendar(year, iso.week, 1)
        sunday = monday + timedelta(days=6)
        periods.append(
            {
                "year": year,
                "date1": monday.isoformat(),
                "date2": sunday.isoformat(),
            }
        )
    return periods
