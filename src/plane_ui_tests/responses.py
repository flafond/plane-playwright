"""Helpers for waiting on the server's responses to UI actions."""

from contextlib import AbstractContextManager

from playwright.sync_api import Page


def expect_saved(page: Page, method: str, path_part: str) -> AbstractContextManager[object]:
    """Wait for the response to a change made inside the `with` block.

    Plane shows a change before the server has saved it, so checking the API without this wait
    could read the old value.

    Args:
        page: The page that makes the change.
        method: HTTP method of the request that saves the change.
        path_part: Text that the request's URL must contain.
    """
    return page.expect_response(
        lambda response: response.request.method == method and path_part in response.url
    )
