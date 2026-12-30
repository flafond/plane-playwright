import pytest

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import stable_dates, unique_name
from plane_ui_tests.pages import PlanePage


@pytest.mark.ui
def test_create_work_item_with_all_properties(
    plane_api: PlaneAPI, plane_page: PlanePage, project: dict[str, object]
) -> None:
    project_id = str(project['id'])
    label, module, parent, assignee = create_prerequisites(plane_api, project_id)

    work_item_name = unique_name('UI work item')
    description = f'Description {unique_name("text")}'
    start_date, due_date = stable_dates()

    issues_page = plane_page.open_work_items(project_id)
    dialog = issues_page.add_work_item()
    dialog.set_title(work_item_name)
    dialog.set_description(description)
    dialog.set_priority('High')
    dialog.select_assignees('tester (You)')
    dialog.select_labels(str(label['name']))
    dialog.select_modules(str(module['name']))
    dialog.set_start_date(start_date)
    dialog.set_due_date(due_date)
    dialog.set_parent(str(parent['name']))
    dialog.save()

    created = next(
        item
        for item in plane_api.list_work_items(settings.workspace_slug, project_id)
        if item['name'] == work_item_name
    )
    stored = plane_api.get_work_item(settings.workspace_slug, project_id, str(created['id']))
    assert stored['name'] == work_item_name
    assert stored['description_html'] and description in stored['description_html']
    assert stored['priority'] == 'high'
    assert set(stored['assignees']) == {str(assignee['id'])}
    assert set(stored['labels']) == {str(label['id'])}
    assert stored['parent'] == str(parent['id'])
    assert stored['start_date'] == start_date.isoformat()
    assert stored['target_date'] == due_date.isoformat()
    module_items = plane_api.list_module_work_items(
        settings.workspace_slug, project_id, str(module['id'])
    )
    assert any(item['id'] == stored['id'] for item in module_items)


def create_prerequisites(
    plane_api: PlaneAPI, project_id: str
) -> tuple[dict[str, object], dict[str, object], dict[str, object], dict[str, object]]:
    label = plane_api.create_label(
        settings.workspace_slug,
        project_id,
        {'name': unique_name('Label'), 'color': '#ff0000'},
    )
    module = plane_api.create_module(
        settings.workspace_slug,
        project_id,
        {
            'name': unique_name('Module'),
            'description': 'Module created for UI test',
            'start_date': '2026-01-01',
            'target_date': '2027-01-01',
        },
    )
    parent = plane_api.create_work_item(
        settings.workspace_slug,
        project_id,
        {
            'name': unique_name('Parent'),
            'description_html': '<p>Parent work item</p>',
            'priority': 'none',
        },
    )
    members = plane_api.list_members(settings.workspace_slug)
    assignee = next(member for member in members if member['email'] == settings.test_email)
    return label, module, parent, assignee
