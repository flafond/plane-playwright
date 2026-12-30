from collections.abc import Iterator

import pytest
from playwright.sync_api import Page

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage

pytest_plugins = ['pytest_playwright']


def pytest_configure(config: pytest.Config) -> None:
    del config


@pytest.fixture
def plane_api() -> PlaneAPI:
    if not settings.api_key:
        pytest.skip('PLANE_API_KEY is required')
    return PlaneAPI(settings.base_url, settings.api_key)


@pytest.fixture
def authenticated_page(page: Page) -> Iterator[Page]:
    if not settings.test_email or not settings.test_password:
        pytest.skip('Plane UI credentials are required')
    page.goto(f'{settings.base_url}/sign-in/', wait_until='networkidle')
    page.locator('input').first.fill(settings.test_email)
    page.get_by_role('button', name='Continue').click()
    page.get_by_placeholder('Enter password').fill(settings.test_password)
    page.get_by_role('button', name='Go to workspace').click()
    page.wait_for_url(f'**/{settings.workspace_slug}/**')
    yield page


@pytest.fixture
def plane_page(authenticated_page: Page) -> PlanePage:
    return PlanePage(authenticated_page, settings.base_url, settings.workspace_slug)


@pytest.fixture
def project(plane_api: PlaneAPI) -> Iterator[dict[str, object]]:
    name = unique_name('Playwright Project')
    identifier = f'PW{unique_name("")[-4:]}'
    created = plane_api.create_project(
        settings.workspace_slug,
        {
            'name': name,
            'identifier': identifier,
            'description': 'Created by Playwright UI tests',
            'module_view': True,
            'cycle_view': True,
            'issue_views_view': True,
        },
    )
    try:
        yield created
    finally:
        project_id = str(created['id'])
        plane_api.delete_project(settings.workspace_slug, project_id)
