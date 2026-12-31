"""Page object for the calendar popover shared by the dialogs."""

import re
from datetime import date

from playwright.sync_api import Page


def months_between(start: date, end: date) -> int:
    """Return how many calendar months the end is after the start, negative if before."""
    return (end.year - start.year) * 12 + end.month - start.month


class DatePicker:
    """Calendar popover opened by a date button."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def select(self, target: date, shown_month: date | None = None) -> None:
        """Pick a date and wait for the calendar to close.

        Args:
            target: The date to pick.
            shown_month: Any date in the month the calendar opens on, which is the month of the
                date already set. Defaults to the current month, for when no date is set.
        """
        self._pick_day(target, shown_month or date.today())
        self.page.get_by_role('button', name='Go to the Next Month').wait_for(state='hidden')

    def select_range(self, start_date: date, end_date: date) -> None:
        """Pick the start and end dates in a calendar that opens on the current month."""
        self._pick_day(start_date, shown_month=date.today())
        self._pick_day(end_date, shown_month=start_date)

    def _pick_day(self, target: date, shown_month: date) -> None:
        self._go_to_month(target, shown_month)
        self.page.get_by_role('button', name=self._day_label(target)).click()

    def _go_to_month(self, target: date, shown_month: date) -> None:
        months = months_between(shown_month, target)
        direction = 'Next' if months > 0 else 'Previous'
        for _ in range(abs(months)):
            self.page.get_by_role('button', name=f'Go to the {direction} Month').click()

    @staticmethod
    def _day_label(target: date) -> re.Pattern[str]:
        if 10 <= target.day <= 20:
            suffix = 'th'
        else:
            suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(target.day % 10, 'th')
        return re.compile(rf'(?:Today, )?[A-Za-z]+, [A-Za-z]+ {target.day}{suffix}, {target.year}')
