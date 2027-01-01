"""Page objects for a project's work items page and its dialogs."""

import re
from datetime import date

from playwright.sync_api import Locator, Page, expect

from plane_ui_tests.date_picker import DatePicker
from plane_ui_tests.responses import expect_saved
from plane_ui_tests.work_item_layouts import WorkItemsLayout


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

    @property
    def add_button(self) -> Locator:
        """Return the button for creating a work item, which has a shorter name on a phone."""
        return self.page.get_by_role('button', name=re.compile('^(Add work item|Work item)$'))

    @property
    def display_button(self) -> Locator:
        return self.page.get_by_role('button', name='Display', exact=True)

    @property
    def analytics_button(self) -> Locator:
        return self.page.get_by_role('button', name='Analytics', exact=True)

    @property
    def layout_tabs(self) -> Locator:
        """Return the layout picker shown when the page's header is wide."""
        return self.page.get_by_role('tablist', name='Layout', exact=True)

    @property
    def layout_menu_button(self) -> Locator:
        """Return the layout picker shown when the page's header is narrow."""
        return self.page.get_by_role('button', name='Layout', exact=True)

    def add_work_item(self) -> CreateNewWorkItemDialog:
        """Open the dialog for creating a work item."""
        self.add_button.click()
        return CreateNewWorkItemDialog(self.page)

    def show_layout[Layout: WorkItemsLayout](self, layout: type[Layout]) -> Layout:
        """Switch to a layout and return its page object.

        The project must have at least one work item visible in the current layout. If the picker
        is a menu, the layout must not be the current one.
        """
        self.wait_until_loaded()
        if self.layout_tabs.is_visible():
            self._choose_layout_tab(layout.tab_name)
        else:
            self._choose_layout_in_menu(layout.tab_name.removesuffix(' Layout'))
        return layout(self.page)

    def offered_layouts(self) -> list[str]:
        """Return the names of the layouts in the picker, opening it if it is a menu."""
        if self.layout_tabs.is_visible():
            labels = self.layout_tabs.get_by_role('tab').evaluate_all(
                'tabs => tabs.map(tab => tab.ariaLabel)'
            )
            return [label.removesuffix(' Layout') for label in labels]
        self.layout_menu_button.click()
        options = self.page.get_by_role('menuitem')
        options.first.wait_for()
        return options.all_inner_texts()

    def wait_until_loaded(self) -> None:
        """Wait for the first work item.

        Plane ignores the layout picker until it has loaded the display settings, then the work
        items.
        """
        self.page.locator('a[href*="/browse/"]').first.wait_for()

    def _choose_layout_tab(self, name: str) -> None:
        tab = self.page.get_by_role('tab', name=name)
        tab.click()
        expect(tab).to_have_attribute('aria-selected', 'true')

    def _choose_layout_in_menu(self, name: str) -> None:
        self.layout_menu_button.click()
        # The menu does not mark the current layout, so wait for the choice to be saved.
        with expect_saved(self.page, 'PATCH', '/user-properties/'):
            self.page.get_by_role('menuitem', name=name, exact=True).click()
