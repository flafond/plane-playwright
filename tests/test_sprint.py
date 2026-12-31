"""Simulate a team member's daily sprint activities on the work items page."""

from dataclasses import dataclass

import pytest
from playwright.sync_api import expect

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import SprintDates, sprint_dates, unique_name
from plane_ui_tests.pages import PlanePage
from plane_ui_tests.work_item_layouts import (
    BoardLayout,
    CalendarLayout,
    ListLayout,
    StateGroupedLayout,
    TableLayout,
    TimelineLayout,
    WorkItemsLayout,
)

STATE_LAYOUTS = [
    pytest.param(BoardLayout, id='board'),
    pytest.param(ListLayout, id='list'),
]
ALL_LAYOUTS = [
    *STATE_LAYOUTS,
    pytest.param(CalendarLayout, id='calendar'),
    pytest.param(TableLayout, id='table'),
    pytest.param(TimelineLayout, id='timeline'),
]


@dataclass(frozen=True)
class SprintWorkItem:
    """A backlog work item in the current sprint, assigned to the signed-in user."""

    api: PlaneAPI
    project_id: str
    id: str
    name: str
    dates: SprintDates

    def stored_state(self) -> str:
        """Return the name of the state that the API reports."""
        state_id = self._stored()['state']
        states = self.api.list_states(settings.workspace_slug, self.project_id)
        return next(str(state['name']) for state in states if state['id'] == state_id)

    def stored_due_date(self) -> str:
        """Return the due date that the API reports, in ISO format."""
        return str(self._stored()['target_date'])

    def stored_comments(self) -> list[str]:
        """Return the HTML of each comment that the API reports."""
        comments = self.api.list_work_item_comments(
            settings.workspace_slug, self.project_id, self.id
        )
        return [str(comment['comment_html']) for comment in comments]

    def _stored(self) -> dict[str, object]:
        return self.api.get_work_item(settings.workspace_slug, self.project_id, self.id)


@pytest.fixture
def sprint_work_items(plane_api: PlaneAPI, project: dict[str, object]) -> list[SprintWorkItem]:
    """Create two work items, so tests can tell that only the intended one changes."""
    project_id = str(project['id'])
    dates = sprint_dates()
    states = plane_api.list_states(settings.workspace_slug, project_id)
    backlog = next(state for state in states if state['name'] == 'Backlog')
    members = plane_api.list_members(settings.workspace_slug)
    active_user = next(member for member in members if member['email'] == settings.test_email)
    created = [
        plane_api.create_work_item(
            settings.workspace_slug,
            project_id,
            {
                'name': unique_name('Sprint work item'),
                'state': str(backlog['id']),
                'assignees': [str(active_user['id'])],
                'target_date': dates.due.isoformat(),
            },
        )
        for _ in range(2)
    ]
    cycle = plane_api.create_cycle(
        settings.workspace_slug,
        project_id,
        {
            'name': unique_name('Current sprint'),
            'project_id': project_id,
            'start_date': dates.start.isoformat(),
            'end_date': dates.end.isoformat(),
        },
    )
    plane_api.add_cycle_work_items(
        settings.workspace_slug, project_id, str(cycle['id']), [str(item['id']) for item in created]
    )
    return [
        SprintWorkItem(plane_api, project_id, str(item['id']), str(item['name']), dates)
        for item in created
    ]


def assert_only_first_changed_state(
    layout: StateGroupedLayout, work_items: list[SprintWorkItem], new_state: str
) -> None:
    """Check both work items' states on the page and through the API."""
    for work_item, state in zip(work_items, (new_state, 'Backlog'), strict=True):
        expect(layout.work_item_in_group(work_item.name, state)).to_be_visible()
        expect(layout.state_label(work_item.name, state)).to_be_visible()
        assert work_item.stored_state() == state


@pytest.mark.ui
@pytest.mark.parametrize('layout_type', STATE_LAYOUTS)
def test_drag_work_item_to_todo(
    plane_page: PlanePage,
    sprint_work_items: list[SprintWorkItem],
    layout_type: type[StateGroupedLayout],
) -> None:
    work_item = sprint_work_items[0]
    layout = plane_page.open_work_items(work_item.project_id).show_layout(layout_type)
    layout.group_by_state()

    layout.drag_to_state(work_item.name, 'Todo')

    assert_only_first_changed_state(layout, sprint_work_items, 'Todo')


@pytest.mark.ui
@pytest.mark.parametrize('layout_type', STATE_LAYOUTS)
def test_change_state_on_work_item(
    plane_page: PlanePage,
    sprint_work_items: list[SprintWorkItem],
    layout_type: type[StateGroupedLayout],
) -> None:
    work_item = sprint_work_items[0]
    layout = plane_page.open_work_items(work_item.project_id).show_layout(layout_type)
    layout.group_by_state()

    layout.change_state(work_item.name, 'In Progress')

    assert_only_first_changed_state(layout, sprint_work_items, 'In Progress')


@pytest.mark.ui
def test_change_due_date_from_calendar(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem]
) -> None:
    work_item, other = sprint_work_items
    dates = work_item.dates
    calendar = plane_page.open_work_items(work_item.project_id).show_layout(CalendarLayout)
    calendar.show_month(dates.due)
    expect(calendar.work_item_on(work_item.name, dates.due)).to_be_visible()

    calendar.open_work_item(work_item.name).change_due_date(dates.due, dates.new_due)

    expect(calendar.work_item_on(work_item.name, dates.new_due)).to_be_visible()
    expect(calendar.work_item_on(work_item.name, dates.due)).to_have_count(0)
    expect(calendar.work_item_on(other.name, dates.due)).to_be_visible()
    assert work_item.stored_due_date() == dates.new_due.isoformat()
    assert other.stored_due_date() == dates.due.isoformat()


@pytest.mark.ui
@pytest.mark.parametrize('layout_type', ALL_LAYOUTS)
def test_comment_on_work_item(
    plane_page: PlanePage,
    sprint_work_items: list[SprintWorkItem],
    layout_type: type[WorkItemsLayout],
) -> None:
    work_item, other = sprint_work_items
    comment = unique_name('Sprint comment')
    layout = plane_page.open_work_items(work_item.project_id).show_layout(layout_type)
    if isinstance(layout, CalendarLayout):
        layout.show_month(work_item.dates.due)

    panel = layout.open_work_item(work_item.name)
    panel.add_comment(comment)

    expect(panel.comment(comment)).to_be_visible()
    stored_comments = work_item.stored_comments()
    assert len(stored_comments) == 1
    assert comment in stored_comments[0]
    assert other.stored_comments() == []
