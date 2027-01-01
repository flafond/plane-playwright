"""Test data for sprint activities, with the values that the API reports for it."""

from dataclasses import dataclass

from plane_ui_tests.api import PlaneAPI
from plane_ui_tests.config import settings
from plane_ui_tests.factories import SprintDates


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
