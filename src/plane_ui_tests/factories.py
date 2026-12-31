import secrets
from dataclasses import dataclass
from datetime import date, timedelta


def unique_name(prefix: str) -> str:
    return f"{prefix} {secrets.token_hex(3).upper()}"


def stable_dates() -> tuple[date, date]:
    today = date.today()
    return today - timedelta(days=365), today + timedelta(days=365)


@dataclass(frozen=True)
class SprintDates:
    """Dates for a sprint in progress and a work item due in it.

    Attributes:
        start: First day of the sprint, before today.
        end: Last day of the sprint, after both due dates.
        due: Due date of the work item, after today.
        new_due: Another date in the same month as `due`, for tests that change the due date.
    """

    start: date
    end: date
    due: date
    new_due: date


def sprint_dates(today: date | None = None) -> SprintDates:
    """Return sprint dates that suit the calendar layout, whatever today's date is.

    The due dates are weekdays, because the calendar hides weekends. They are in the middle of
    next month because the last days of this month may leave no later date to move to.
    """
    today = today or date.today()
    next_month = (today.replace(day=1) + timedelta(days=31)).replace(day=1)
    due = next_month.replace(day=8)
    while due.weekday() >= 5:
        due += timedelta(days=1)
    return SprintDates(
        start=today - timedelta(days=7),
        end=due + timedelta(days=14),
        due=due,
        new_due=due + timedelta(days=7),
    )
