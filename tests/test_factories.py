from datetime import date, timedelta

from plane_ui_tests.factories import sprint_dates


def test_sprint_dates_are_usable_on_every_day_for_five_years() -> None:
    for offset in range(5 * 366):
        today = date(2026, 1, 1) + timedelta(days=offset)
        dates = sprint_dates(today)
        assert dates.start < today < dates.due < dates.new_due < dates.end
        assert (dates.due.year, dates.due.month) == (dates.new_due.year, dates.new_due.month)
        assert dates.due.weekday() < 5 and dates.new_due.weekday() < 5
        assert 7 <= dates.due.day and dates.new_due.day <= 22
