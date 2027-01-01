"""Check Plane's layout on different screens, and that key tasks work on the smaller ones."""

from collections.abc import Iterable

import pytest
from playwright.sync_api import Locator, expect

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import unique_name
from plane_ui_tests.pages import PlanePage
from plane_ui_tests.screens import (
    DESKTOP,
    PHONE,
    TABLET_LANDSCAPE,
    TABLET_PORTRAIT,
    Screen,
)
from plane_ui_tests.sprint import SprintWorkItem
from plane_ui_tests.work_item_layouts import BoardLayout, CalendarLayout, ListLayout
from plane_ui_tests.work_items import IssuesPage

SMALL_SCREENS = (PHONE, TABLET_PORTRAIT, TABLET_LANDSCAPE)
ALL_SCREENS = (*SMALL_SCREENS, DESKTOP)

# Rounding to whole pixels can hide a sliver of a control that is fully on the screen.
FULLY_SHOWN = 0.99


def on_screens(
    screens: Iterable[Screen], plane_bugs: dict[Screen, str] | None = None
) -> pytest.MarkDecorator:
    """Run a test once on each screen.

    Args:
        screens: The screens to emulate.
        plane_bugs: Reasons why Plane itself fails the test on some screens. The test is reported
            as failed once Plane passes it, as a reminder to remove the reason.
    """
    bugs = plane_bugs or {}
    return pytest.mark.parametrize(
        'screen',
        [
            pytest.param(
                screen,
                id=screen.name,
                marks=[
                    pytest.mark.browser_context_args(**screen.context_args()),
                    *(
                        [pytest.mark.xfail(reason=bugs[screen], raises=AssertionError, strict=True)]
                        if screen in bugs
                        else []
                    ),
                ],
            )
            for screen in screens
        ],
    )


def open_uncrowded_work_items(plane_page: PlanePage, project_id: str, screen: Screen) -> IssuesPage:
    """Open the work items page, collapsing the sidebar if a user would have to."""
    issues_page = plane_page.open_work_items(project_id)
    issues_page.wait_until_loaded()
    if screen.crowded_by_sidebar:
        plane_page.sidebar.collapse()
    return issues_page


def expect_fully_shown(*controls: Locator) -> None:
    """Check that no control is cut off.

    Clicking a control does not prove this, because Playwright can scroll to a control that a
    user cannot reach.
    """
    for control in controls:
        # Loading the page can take longer than `expect` waits. A cut-off control passes this step.
        control.wait_for()
        expect(control).to_be_in_viewport(ratio=FULLY_SHOWN)


@pytest.mark.ui
@on_screens(
    ALL_SCREENS,
    plane_bugs={
        PHONE: 'Plane 1.5.3 opens the sidebar over the page instead of collapsing it: '
        'https://github.com/makeplane/plane/issues/9356'
    },
)
def test_sidebar_on_first_visit(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    plane_page.open_work_items(sprint_work_items[0].project_id).wait_until_loaded()

    if screen.sidebar_docked:
        expect(plane_page.sidebar.collapse_button).to_be_visible()
    else:
        expect(plane_page.sidebar.expand_button).to_be_visible()


@pytest.mark.ui
@on_screens(ALL_SCREENS)
def test_layout_picker(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    project_id = sprint_work_items[0].project_id
    issues_page = plane_page.open_work_items(project_id)
    issues_page.wait_until_loaded()
    if not screen.sidebar_docked:
        plane_page.sidebar.collapse()

    expect(issues_page.layout_tabs).to_be_visible(visible=screen.has_layout_tabs)
    expect(issues_page.layout_menu_button).to_be_visible(visible=not screen.has_layout_tabs)
    assert issues_page.offered_layouts() == list(screen.layouts)


@pytest.mark.ui
@on_screens(ALL_SCREENS)
def test_list_row(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    work_item = sprint_work_items[0]
    plane_page.open_work_items(work_item.project_id).wait_until_loaded()

    # A new project shows its work items as a list.
    layout = ListLayout(plane_page.page)

    assert layout.has_single_line_row(work_item.name) == screen.single_line_rows


@pytest.mark.ui
@on_screens(ALL_SCREENS)
def test_work_item_panel_width(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    work_item = sprint_work_items[0]
    open_uncrowded_work_items(plane_page, work_item.project_id, screen)

    panel = ListLayout(plane_page.page).open_work_item(work_item.name)

    assert panel.share_of_content() == pytest.approx(screen.panel_share, abs=0.02)


@pytest.mark.ui
@on_screens(ALL_SCREENS)
def test_calendar_work_items(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    work_item = sprint_work_items[0]
    due = work_item.dates.due
    issues_page = open_uncrowded_work_items(plane_page, work_item.project_id, screen)
    calendar = issues_page.show_layout(CalendarLayout)
    calendar.show_month(due)

    if screen.is_phone:
        expect(calendar.work_item_below(work_item.name)).to_have_count(0)
        calendar.select_day(due)
        expect(calendar.work_item_below(work_item.name)).to_be_visible()
    else:
        expect(calendar.work_item_on(work_item.name, due)).to_be_visible()


@pytest.mark.ui
@on_screens(
    ALL_SCREENS,
    plane_bugs={
        TABLET_PORTRAIT: 'Plane 1.5.3 cuts off the header beside the open sidebar: '
        'bugreports/buttons-at-768.md'
    },
)
def test_work_items_controls_fit(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    issues_page = plane_page.open_work_items(sprint_work_items[0].project_id)
    issues_page.wait_until_loaded()
    if not screen.sidebar_docked:
        plane_page.sidebar.collapse()

    picker = issues_page.layout_tabs if screen.has_layout_tabs else issues_page.layout_menu_button
    expect_fully_shown(
        picker, issues_page.display_button, issues_page.analytics_button, issues_page.add_button
    )


@pytest.mark.ui
@on_screens(ALL_SCREENS)
def test_cycles_controls_fit(
    plane_page: PlanePage, project: dict[str, object], screen: Screen
) -> None:
    cycles_page = plane_page.open_cycles(str(project['id']))
    if not screen.sidebar_docked:
        plane_page.sidebar.collapse()

    expect_fully_shown(cycles_page.add_button)


@pytest.mark.ui
@on_screens(
    ALL_SCREENS,
    plane_bugs={
        TABLET_PORTRAIT: 'Plane 1.5.3 cuts off the header beside the open sidebar: '
        'bugreports/buttons-at-768.md'
    },
)
def test_views_controls_fit(
    plane_page: PlanePage, project: dict[str, object], screen: Screen
) -> None:
    views_page = plane_page.open_views(str(project['id']))
    if not screen.sidebar_docked:
        plane_page.sidebar.collapse()

    expect_fully_shown(views_page.add_button)


# Plane 1.5.3 passes at 768 if the workspace name is very short, such as 'Acme', because a longer
# name takes up the space that the avatar needs.
@pytest.mark.ui
@on_screens(
    ALL_SCREENS,
    plane_bugs={
        TABLET_PORTRAIT: 'Plane 1.5.3 pushes the user menu off the right edge: '
        'https://github.com/makeplane/plane/issues/11056'
    },
)
def test_user_menu_fits(plane_page: PlanePage, project: dict[str, object], screen: Screen) -> None:
    plane_page.open_work_items(str(project['id']))

    expect_fully_shown(plane_page.user_menu_button)


@pytest.mark.ui
@on_screens(SMALL_SCREENS)
def test_create_work_item(
    plane_api: PlaneAPI,
    plane_page: PlanePage,
    sprint_work_items: list[SprintWorkItem],
    screen: Screen,
) -> None:
    project_id = sprint_work_items[0].project_id
    name = unique_name('Responsive work item')
    issues_page = open_uncrowded_work_items(plane_page, project_id, screen)
    expect_fully_shown(issues_page.add_button)

    dialog = issues_page.add_work_item()
    dialog.set_title(name)
    dialog.set_priority('High')
    dialog.save()

    stored = plane_api.list_work_items(settings.workspace_slug, project_id)
    assert [item['priority'] for item in stored if item['name'] == name] == ['high']


@pytest.mark.ui
@on_screens(SMALL_SCREENS)
def test_change_state_on_board(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    work_item, other = sprint_work_items
    issues_page = open_uncrowded_work_items(plane_page, work_item.project_id, screen)
    board = issues_page.show_layout(BoardLayout)

    board.change_state(work_item.name, 'In Progress')

    expect(board.work_item_in_group(work_item.name, 'In Progress')).to_be_visible()
    assert work_item.stored_state() == 'In Progress'
    assert other.stored_state() == 'Backlog'


@pytest.mark.ui
@on_screens(SMALL_SCREENS)
def test_comment_from_list(
    plane_page: PlanePage, sprint_work_items: list[SprintWorkItem], screen: Screen
) -> None:
    work_item = sprint_work_items[0]
    comment = unique_name('Responsive comment')
    open_uncrowded_work_items(plane_page, work_item.project_id, screen)

    panel = ListLayout(plane_page.page).open_work_item(work_item.name)
    panel.add_comment(comment)

    expect(panel.comment(comment)).to_be_visible()
    stored_comments = work_item.stored_comments()
    assert len(stored_comments) == 1
    assert comment in stored_comments[0]
