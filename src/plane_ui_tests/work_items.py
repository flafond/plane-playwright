"""Page objects for a project's work items page and its dialogs."""

import re
from datetime import date

from playwright.sync_api import Locator, Page


class DatePicker:
    """Calendar popover opened by a date button."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def select(self, target: date) -> None:
        """Pick a date and wait for the calendar to close.

        Assumes the calendar opens on the current month.
        """
        self._go_to_month(target)
        self.page.get_by_role('button', name=self._day_label(target)).click()
        self.page.get_by_role('button', name='Go to the Next Month').wait_for(state='hidden')

    def _go_to_month(self, target: date) -> None:
        today = date.today()
        months = (target.year - today.year) * 12 + target.month - today.month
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


class CreateNewWorkItemDialog:
    """Dialog for creating a work item, opened by `IssuesPage.add_work_item()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def _title_input(self) -> Locator:
        return self.page.locator('input[placeholder="Title"]')

    def set_title(self, title: str) -> None:
        self._title_input.fill(title)

    def set_description(self, description: str) -> None:
        self.page.locator('[contenteditable="true"]').fill(description)

    def set_priority(self, priority: str) -> None:
        """Choose a priority by its displayed name, assuming none has been set yet."""
        self.page.get_by_role('button', name='Priority, None').click()
        self._click_text(priority)

    def select_assignees(self, *names: str) -> None:
        self._select_options('Assignees', names)

    def select_labels(self, *names: str) -> None:
        self._select_options('Labels', names)

    def select_modules(self, *names: str) -> None:
        self._select_options('Modules', names)

    def set_start_date(self, start_date: date) -> None:
        self._set_date('Start date', start_date)

    def set_due_date(self, due_date: date) -> None:
        self._set_date('Due date', due_date)

    def set_parent(self, name: str) -> None:
        self._click_button('Add parent')
        # The name also appears in the work item list behind the dialog.
        self.page.get_by_role('option').get_by_text(name, exact=True).click()

    def save(self) -> None:
        """Save the work item and wait for the dialog to close."""
        self._click_button('Save')
        self._title_input.wait_for(state='hidden')

    def _select_options(self, trigger: str, names: tuple[str, ...]) -> None:
        self._click_button(trigger)
        for name in names:
            self._click_text(name)
        self.page.keyboard.press('Escape')

    def _set_date(self, trigger: str, target: date) -> None:
        self._click_button(trigger)
        DatePicker(self.page).select(target)

    def _click_button(self, name: str) -> None:
        self.page.get_by_role('button', name=name, exact=True).click()

    def _click_text(self, text: str) -> None:
        self.page.get_by_text(text, exact=True).click()


class IssuesPage:
    """A project's work items page, opened by `PlanePage.open_work_items()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def add_work_item(self) -> CreateNewWorkItemDialog:
        """Open the dialog for creating a work item."""
        self.page.get_by_role('button', name='Add work item').click()
        return CreateNewWorkItemDialog(self.page)
