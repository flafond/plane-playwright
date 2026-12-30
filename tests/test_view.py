import pytest
from playwright.sync_api import Page

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage


@pytest.mark.ui
def test_create_view_with_priority_and_assignee_filters(
    plane_api: PlaneAPI, plane_page: PlanePage, project: dict[str, object], authenticated_page: Page
) -> None:
    project_id = str(project['id'])
    members = plane_api.list_members(settings.workspace_slug)
    admin = next(member for member in members if member['email'] == settings.test_email)
    work_items = [
        plane_api.create_work_item(
            settings.workspace_slug,
            project_id,
            {
                'name': unique_name('Matching work item'),
                'description_html': '<p>Matches saved view</p>',
                'priority': priority,
                'assignees': [str(admin['id'])],
            },
        )
        for priority in ('urgent', 'high')
    ]
    assert len(work_items) >= 2

    view_name = unique_name('UI view')
    plane_page.open_views(project_id)
    page = authenticated_page
    page.get_by_role('button', name='Add view').click()
    page.get_by_placeholder('Title').fill(view_name)
    dialog = page.locator('[role=presentation]').filter(has_text='Create View')

    dialog.locator('[role=combobox]').last.click()
    page.get_by_text('Priority', exact=True).last.click()
    page.get_by_text('Urgent', exact=True).click()
    page.get_by_text('High', exact=True).click()
    page.keyboard.press('Escape')

    dialog.locator('[role=combobox]').last.click()
    page.get_by_text('Assignees', exact=True).last.click()
    page.get_by_text('tester', exact=True).click()
    page.keyboard.press('Escape')
    with page.expect_response(
        lambda response: (
            response.request.method == 'POST' and f'/projects/{project_id}/views/' in response.url
        )
    ) as view_response:
        dialog.get_by_role('button', name='Create View').click()
    view_id = str(view_response.value.json()['id'])
    response = page.request.get(
        f'{settings.base_url}/api/workspaces/{settings.workspace_slug}/'
        f'projects/{project_id}/views/{view_id}/'
    )
    assert response.ok, response.text()
    stored = response.json()
    assert stored['name'] == view_name
    assert stored['rich_filters']['and'] == [
        {'priority__in': 'urgent,high'},
        {'assignee_id__in': str(admin['id'])},
    ]
