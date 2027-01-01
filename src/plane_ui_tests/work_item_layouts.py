"""Page objects for the layouts of a project's work items page."""

import re
from abc import ABC, abstractmethod
from datetime import date

from playwright.sync_api import Locator, Page

from plane_ui_tests.date_picker import months_between
from plane_ui_tests.responses import expect_saved
from plane_ui_tests.work_item_panel import WorkItemPanel


class WorkItemsLayout:
    """Behavior shared by all layouts, which are opened by `IssuesPage.show_layout()`."""

    tab_name: str

    def __init__(self, page: Page) -> None:
        self.page = page

    def open_work_item(self, name: str) -> WorkItemPanel:
        """Open a work item in the side panel."""
        # The timeline shows each name twice, in its sidebar and on its bar.
        self.page.get_by_text(name, exact=True).first.click()
        return WorkItemPanel(self.page)


class StateGroupedLayout(WorkItemsLayout, ABC):
    """A layout that can show a group of work items for each state."""

    def group_by_state(self) -> None:
        """Group the work items by state, using the Display menu."""
        self.page.get_by_role('button', name='Display', exact=True).click()
        self.page.get_by_role('menuitem', name=re.compile('^Group by')).click()
        self.page.get_by_role('menuitemradio', name='States', exact=True).click()
        # The first Escape closes the submenu and the second closes the Display menu.
        self.page.keyboard.press('Escape')
        self.page.keyboard.press('Escape')
        self.page.get_by_role('menu', name='Display').wait_for(state='hidden')

    def drag_to_state(self, name: str, state: str) -> None:
        """Drag a work item into a state's group and wait for the server to save it."""
        with expect_saved(self.page, 'PATCH', '/issues/'):
            self._work_item(name).drag_to(self._group(state))

    def change_state(self, name: str, state: str) -> None:
        """Choose a state on the work item itself and wait for the server to save it."""
        self._work_item(name).get_by_role('button', name='State, ').click()
        with expect_saved(self.page, 'PATCH', '/issues/'):
            self.page.get_by_role('option', name=state, exact=True).click()

    def work_item_in_group(self, name: str, state: str) -> Locator:
        """Return the work item, only if it is in the state's group."""
        return self._group(state).get_by_role('link', name=name)

    def state_label(self, name: str, state: str) -> Locator:
        """Return the state shown on the work item itself, only if it is the given state."""
        return self._work_item(name).get_by_role('button', name=f'State, {state}', exact=True)

    def _work_item(self, name: str) -> Locator:
        return self.page.get_by_role('link', name=name)

    @abstractmethod
    def _group(self, state: str) -> Locator:
        """Return the drop area for a state, which contains the state's work items."""


class BoardLayout(StateGroupedLayout):
    """Board with a column for each state."""

    tab_name = 'Board Layout'

    def _group(self, state: str) -> Locator:
        # Match the state in the column's header only, because each card shows its state too.
        # Only a column's drop area scrolls; the area for deleting work items does not.
        drop_area = 'div[data-drop-target-for-element][data-auto-scrollable]'
        header = f'div:first-child:not(:has({drop_area})) :text-is("{state}")'
        return self.page.locator(f'div:has(> {header}) {drop_area}')


class ListLayout(StateGroupedLayout):
    """List with a section for each state, once grouped by state."""

    tab_name = 'List Layout'

    def has_single_line_row(self, name: str) -> bool:
        """Return whether the row shows the state beside the work item's name, not below it."""
        row = self._work_item(name)
        title = row.get_by_text(name, exact=True).bounding_box()
        state = row.get_by_role('button', name='State, ').bounding_box()
        assert title and state, 'The row must be visible'
        return state['y'] < title['y'] + title['height']

    def _group(self, state: str) -> Locator:
        # A work item's own state button is named 'State, Todo', so it is not an exact match.
        header = self.page.get_by_role('button', name=state, exact=True)
        return self.page.locator('div[data-drop-target-for-element]').filter(has=header)


class CalendarLayout(WorkItemsLayout):
    """Month calendar showing work items on their due dates.

    Weekends are hidden by default.
    """

    tab_name = 'Calendar Layout'

    def show_month(self, target: date) -> None:
        """Go to the target's month, assuming the calendar shows the current month."""
        months = months_between(date.today(), target)
        direction = 'Next' if months > 0 else 'Prev'
        for _ in range(abs(months)):
            self.page.get_by_role('button', name=direction, exact=True).click()
        self.page.get_by_role('button', name=f'{target:%B %Y}', exact=True).wait_for()

    def select_day(self, day: date) -> None:
        """Show a day's work items below the calendar, which is possible only on a phone."""
        self.page.get_by_role('button', name=str(day.day), exact=True).click()

    def work_item_below(self, name: str) -> Locator:
        """Return the work item, only if it is in the selected day's list on a phone."""
        # The day cells also contain the work item, but a phone hides it there.
        return self.page.get_by_text(name, exact=True).filter(visible=True)

    def work_item_on(self, name: str, day: date) -> Locator:
        """Return the work item, only if it is on the given day of the month shown.

        Use days from the 7th to the 22nd. Others can also appear in the weeks of the months
        before and after.
        """
        day_cell = self.page.locator('div[data-drop-target-for-element]').filter(
            has_text=re.compile(rf'^\s*{day.day}(?!\d)')
        )
        return day_cell.get_by_role('link', name=name)


class TableLayout(WorkItemsLayout):
    """Table with a row for each work item."""

    tab_name = 'Table Layout'


class TimelineLayout(WorkItemsLayout):
    """Gantt chart of the work items."""

    tab_name = 'Timeline Layout'
