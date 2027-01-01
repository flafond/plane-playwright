"""Page object for the panel that shows a work item beside the layout it was opened from."""

from datetime import date

from playwright.sync_api import Locator, Page

from plane_ui_tests.date_picker import DatePicker
from plane_ui_tests.responses import expect_saved


class WorkItemPanel:
    """Work item side panel, opened by `WorkItemsLayout.open_work_item()`."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def _panel(self) -> Locator:
        return self.page.locator('#full-screen-portal')

    def share_of_content(self) -> float:
        """Return the share of the page content's width that the panel takes up."""
        content = self._panel.locator('> div')
        content_box = content.bounding_box()
        panel_box = content.locator('> div').bounding_box()
        assert content_box and panel_box, 'The panel must be open'
        return panel_box['width'] / content_box['width']

    def change_due_date(self, current: date, new: date) -> None:
        """Replace the due date and wait for the server to save it."""
        # The due date button has no label of its own, only the date it shows.
        self._panel.get_by_role('button', name=f'{current:%b %d, %Y}', exact=True).click()
        with expect_saved(self.page, 'PATCH', '/issues/'):
            DatePicker(self.page).select(new, shown_month=current)

    def add_comment(self, text: str) -> None:
        """Type a comment, submit it with Enter and wait for the server to save it."""
        editor = self._panel.locator('[id^="add_comment_"] [contenteditable="true"]')
        editor.fill(text)
        with expect_saved(self.page, 'POST', '/comments/'):
            editor.press('Enter')

    def comment(self, text: str) -> Locator:
        """Return the posted comment containing the text, not the box for typing a new one."""
        return self._panel.locator('[id^="comment-"]').filter(has_text=text)
