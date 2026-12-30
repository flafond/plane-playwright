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
    dialog = plane_page.open_views(project_id).add_view()
    dialog.set_title(view_name)
    dialog.filter_by_priorities('Urgent', 'High')
    dialog.filter_by_assignees('tester')
    view_id = dialog.save()

    response = authenticated_page.request.get(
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
