"""Page objects for a project's cycles pages and their dialogs."""

import re
from datetime import date

from playwright.sync_api import Locator, Page

from plane_ui_tests.date_picker import DatePicker


class CreateCycleDialog:
    """Dialog for creating a cycle, opened by `CyclesPage.add_cycle()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def _title_input(self) -> Locator:
        return self.page.get_by_placeholder('Title')

    def set_title(self, title: str) -> None:
        self._title_input.fill(title)

    def set_date_range(self, start_date: date, end_date: date) -> None:
        self.page.get_by_role('button', name='Start date - End date').click()
        DatePicker(self.page).select_range(start_date, end_date)

    def save(self) -> None:
        """Create the cycle and wait for the dialog to close."""
        self.page.get_by_role('button', name='Create cycle').last.click()
        self._title_input.wait_for(state='hidden')


class AddExistingWorkItemsDialog:
    """Dialog for adding work items, opened by `CyclePage.add_existing_work_items()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def select_work_items(self, *names: str) -> None:
        for name in names:
            self.page.get_by_text(name, exact=True).click()

    def save(self) -> None:
        """Add the selected work items and wait for the server to respond."""
        with self.page.expect_response(
            lambda response: (
                response.request.method == 'POST' and response.url.endswith('/cycle-issues/')
            )
        ):
            self.page.get_by_role('button', name='Add selected work items').click()


class CyclePage:
    """A single cycle's page, opened by `CyclesPage.open_cycle()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def add_existing_work_items(self) -> AddExistingWorkItemsDialog:
        """Open the dialog for adding existing work items to the cycle."""
        self.page.get_by_role('button', name='Add existing work item').click()
        return AddExistingWorkItemsDialog(self.page)


class CyclesPage:
    """A project's cycles page, opened by `PlanePage.open_cycles()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def add_button(self) -> Locator:
        """Return the button for creating a cycle, which has a shorter name on a phone."""
        return self.page.get_by_role('button', name=re.compile('^(Add cycle|Add)$'))

    def add_cycle(self) -> CreateCycleDialog:
        """Open the dialog for creating a cycle."""
        self.add_button.click()
        return CreateCycleDialog(self.page)

    def open_cycle(self, name: str) -> CyclePage:
        """Open a listed cycle by its name."""
        self.page.get_by_text(name, exact=True).click()
        # Require an ID after 'cycles/', because the list page's URL is the same without one.
        self.page.wait_for_url(re.compile(r'/projects/[^/]+/cycles/[^/]+/?$'))
        return CyclePage(self.page)
