"""Simulate a team member's daily sprint activities on the work items page."""

import pytest
from playwright.sync_api import expect

from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage
from plane_ui_tests.sprint import SprintWorkItem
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
