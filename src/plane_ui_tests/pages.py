from playwright.sync_api import Page

from plane_ui_tests.cycles import CyclesPage
from plane_ui_tests.views import ViewsPage
from plane_ui_tests.work_items import IssuesPage


class PlanePage:
    def __init__(self, page: Page, base_url: str, workspace_slug: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.workspace_slug = workspace_slug

    def open_project(self, project_id: str) -> None:
        self.page.goto(
            f"{self.base_url}/{self.workspace_slug}/projects/{project_id}/",
            wait_until="domcontentloaded",
        )

    def open_work_items(self, project_id: str) -> IssuesPage:
        self.page.goto(
            f"{self.base_url}/{self.workspace_slug}/projects/{project_id}/issues/",
            wait_until="domcontentloaded",
        )
        return IssuesPage(self.page)

    def open_cycles(self, project_id: str) -> CyclesPage:
        self.page.goto(
            f"{self.base_url}/{self.workspace_slug}/projects/{project_id}/cycles/",
            wait_until="domcontentloaded",
        )
        return CyclesPage(self.page)

    def open_views(self, project_id: str) -> ViewsPage:
        self.page.goto(
            f"{self.base_url}/{self.workspace_slug}/projects/{project_id}/views/",
            wait_until="domcontentloaded",
        )
        return ViewsPage(self.page)
