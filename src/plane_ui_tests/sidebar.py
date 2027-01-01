"""Page object for the navigation sidebar, which is on every page."""

from playwright.sync_api import Locator, Page


class Sidebar:
    """Navigation sidebar, which can be collapsed."""

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def panel(self) -> Locator:
        # Plane keeps a second copy of the sidebar off-screen, without this ID.
        return self.page.locator('#main-sidebar')

    @property
    def collapse_button(self) -> Locator:
        """Return the button that is shown only while the sidebar is open."""
        return self.panel.get_by_role('button', name='Collapse sidebar')

    @property
    def expand_button(self) -> Locator:
        """Return the button that is shown only while the sidebar is collapsed."""
        return self.page.get_by_role('button', name='Expand sidebar')

    def collapse(self) -> None:
        """Collapse the sidebar, assuming it is open."""
        self.collapse_button.click()
        self.expand_button.wait_for()
