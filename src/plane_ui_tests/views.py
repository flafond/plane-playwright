"""Page objects for a project's views page and its dialogs."""

from playwright.sync_api import Locator, Page


class CreateViewDialog:
    """Dialog for creating a view, opened by `ViewsPage.add_view()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def _dialog(self) -> Locator:
        return self.page.locator('[role=presentation]').filter(has_text='Create View')

    def set_title(self, title: str) -> None:
        self.page.get_by_placeholder('Title').fill(title)

    def filter_by_priorities(self, *priorities: str) -> None:
        """Match any of the priorities, given by their displayed names."""
        self._add_filter('Priority', priorities)

    def filter_by_assignees(self, *names: str) -> None:
        """Match any of the assignees, given by their displayed names."""
        self._add_filter('Assignees', names)

    def save(self) -> str:
        """Create the view and return its ID from the server's response."""
        with self.page.expect_response(
            lambda response: response.request.method == 'POST' and '/views/' in response.url
        ) as view_response:
            self._dialog.get_by_role('button', name='Create View').click()
        return str(view_response.value.json()['id'])

    def _add_filter(self, field: str, options: tuple[str, ...]) -> None:
        self._dialog.locator('[role=combobox]').last.click()
        # The field name can also appear in a filter that was already added.
        self.page.get_by_text(field, exact=True).last.click()
        for option in options:
            self.page.get_by_text(option, exact=True).click()
        self.page.keyboard.press('Escape')


class ViewsPage:
    """A project's views page, opened by `PlanePage.open_views()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def add_button(self) -> Locator:
        return self.page.get_by_role('button', name='Add view')

    def add_view(self) -> CreateViewDialog:
        """Open the dialog for creating a view."""
        self.add_button.click()
        return CreateViewDialog(self.page)
