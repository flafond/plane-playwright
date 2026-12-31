import json
from collections.abc import Iterator
from typing import Any

import pytest
from filelock import FileLock
from playwright.sync_api import Browser, Page, StorageState
from pytest_playwright.pytest_playwright import CreateContextCallback

from plane_ui_tests.api import PlaneAPI, fetch_version
from plane_ui_tests.config import settings
from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage

pytest_plugins = ['pytest_playwright', 'ui_test_healer.plugin']

ACTION_TIMEOUT_MS = 10_000
NAVIGATION_TIMEOUT_MS = 30_000


def pytest_configure(config: pytest.Config) -> None:
    del config


def pytest_ui_healer_app_version() -> str:
    """Tell the healer which Plane version a failed test ran against."""
    return fetch_version(settings.base_url)


@pytest.fixture(scope='session')
def base_url() -> str:
    """Give Playwright the configured Plane URL.

    Also replaces pytest-playwright's own fixture, which triggers a pytest deprecation warning.
    """
    return settings.base_url


@pytest.fixture
def plane_api() -> PlaneAPI:
    if not settings.api_key:
        pytest.skip('PLANE_API_KEY is required')
    return PlaneAPI(settings.base_url, settings.api_key)


@pytest.fixture(scope='session')
def signed_in_state(
    browser: Browser,
    browser_context_args: dict[str, Any],
    tmp_path_factory: pytest.TempPathFactory,
    worker_id: str,
) -> StorageState:
    """Return the browser state from a single sign-in, for tests to reuse.

    Under pytest-xdist, the first worker signs in and the others reuse its state. A test that
    signs out must use the `page` fixture and `sign_in()` instead, or it ends the session for
    every other test.
    """
    if not settings.test_email or not settings.test_password:
        pytest.skip('Plane UI credentials are required')
    if worker_id == 'master':
        return create_signed_in_state(browser, browser_context_args)

    # Each worker has its own temporary directory; the parent is shared within this run only.
    state_file = tmp_path_factory.getbasetemp().parent / 'signed_in_state.json'
    with FileLock(f'{state_file}.lock'):
        if not state_file.exists():
            state = create_signed_in_state(browser, browser_context_args)
            state_file.write_text(json.dumps(state))
        return json.loads(state_file.read_text())


def create_signed_in_state(browser: Browser, browser_context_args: dict[str, Any]) -> StorageState:
    """Sign in using a temporary browser context and return its state."""
    context = browser.new_context(**browser_context_args)
    try:
        sign_in(context.new_page())
        return context.storage_state()
    finally:
        context.close()


def sign_in(page: Page) -> None:
    """Sign in as the test user and wait for the workspace to open."""
    page.goto(f'{settings.base_url}/sign-in/', wait_until='networkidle')
    page.locator('input').first.fill(settings.test_email)
    page.get_by_role('button', name='Continue').click()
    page.get_by_placeholder('Enter password').fill(settings.test_password)
    page.get_by_role('button', name='Go to workspace').click()
    page.wait_for_url(f'**/{settings.workspace_slug}/**')


@pytest.fixture
def authenticated_page(new_context: CreateContextCallback, signed_in_state: StorageState) -> Page:
    """Open a page in a fresh browser context that is already signed in."""
    page = new_context(storage_state=signed_in_state).new_page()
    page.set_default_timeout(ACTION_TIMEOUT_MS)
    page.set_default_navigation_timeout(NAVIGATION_TIMEOUT_MS)
    return page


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
