from datetime import date, timedelta

import pytest
from playwright.sync_api import Page

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage


@pytest.mark.ui
def test_create_cycle_with_work_items(
    plane_api: PlaneAPI, plane_page: PlanePage, project: dict[str, object], authenticated_page: Page
) -> None:
    project_id = str(project['id'])
    work_items = [
        plane_api.create_work_item(
            settings.workspace_slug,
            project_id,
            {
                'name': unique_name('Cycle work item'),
                'description_html': '<p>Cycle work item</p>',
                'priority': 'medium',
            },
        )
        for _ in range(2)
    ]
    cycle_name = unique_name('UI cycle')
    description = f'Cycle description {unique_name("text")}'
    start_date = date.today() + timedelta(days=30)
    end_date = date.today() + timedelta(days=60)

    plane_page.open_cycles(project_id)
    page = authenticated_page
    page.get_by_role('button', name='Add cycle').click()
    page.get_by_placeholder('Title').fill(cycle_name)
    page.get_by_role('button', name='Start date - End date').click()
    page.get_by_role('button', name='Go to the Next Month').click()
    page.get_by_text(str(start_date.day), exact=True).last.click()
    page.get_by_role('button', name='Go to the Next Month').click()
    page.get_by_text(str(end_date.day), exact=True).last.click()
    page.get_by_role('button', name='Create cycle').last.click()
    page.wait_for_timeout(1_000)

    page.get_by_text(cycle_name, exact=True).click()
    page.wait_for_url(f'**/projects/{project_id}/cycles/**')
    page.get_by_role('button', name='Add existing work item').click()
    for work_item in work_items:
        page.get_by_text(str(work_item['name']), exact=True).click()
    page.get_by_role('button', name='Add selected work items').click()
    page.wait_for_timeout(1_000)

    cycle = next(
        item
        for item in plane_api.session.get(
            plane_api.base_url
            + f'/api/v1/workspaces/{settings.workspace_slug}/projects/{project_id}/cycles/'
        ).json()['results']
        if item['name'] == cycle_name
    )
    update = plane_api.session.patch(
        plane_api.base_url + f'/api/v1/workspaces/{settings.workspace_slug}/projects/{project_id}/'
        f'cycles/{cycle["id"]}/',
        json={'description': description},
    )
    assert update.ok, update.text
    stored = plane_api.get_cycle(settings.workspace_slug, project_id, str(cycle['id']))
    assert stored['name'] == cycle_name
    assert stored['description'] == description
    assert stored['start_date'].startswith(start_date.isoformat())
    assert stored['end_date'].startswith(end_date.isoformat())
    assigned = plane_api.list_cycle_work_items(
        settings.workspace_slug, project_id, str(cycle['id'])
    )
    assert {item['id'] for item in assigned} == {str(item['id']) for item in work_items}
