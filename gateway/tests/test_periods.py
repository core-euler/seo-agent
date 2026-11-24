from datetime import date

from app.periods import same_week_previous_years

ANCHOR = "2026-11-17"


def test_periods_cover_same_iso_week():
    anchor_iso = date.fromisoformat(ANCHOR).isocalendar()

    for period in same_week_previous_years(ANCHOR, 3):
        date1 = date.fromisoformat(period["date1"])
        date2 = date.fromisoformat(period["date2"])

        assert date1.weekday() == 0
        assert date2.weekday() == 6
        assert (date2 - date1).days == 6
        assert date1.isocalendar().week == anchor_iso.week
        assert date2.isocalendar().week == anchor_iso.week
        assert date1.isocalendar().year == period["year"]


def test_periods_years_descend():
    periods = same_week_previous_years(ANCHOR, 2)
    anchor_year = date.fromisoformat(ANCHOR).year

    assert len(periods) == 2
    assert [period["year"] for period in periods] == [anchor_year - 1, anchor_year - 2]


def test_periods_date_format():
    for period in same_week_previous_years(ANCHOR, 3):
        for key in ("date1", "date2"):
            assert len(period[key]) == 10
            assert date.fromisoformat(period[key]).isoformat() == period[key]
