# Plane Playwright UI Tests

Python/Playwright tests exercise Plane UI flows and verify persisted state through its API.

## Setup

1. Install dependencies and the Chromium browser:

   ```bash
   uv sync
   uv run playwright install chromium
   ```

2. Copy `.env.example` to `.env` and set:
   * `PLANE_BASE_URL`
   * `PLANE_WORKSPACE_SLUG`
   * a personal access token in `PLANE_API_KEY`
   * credentials for a workspace administrator in `PLANE_TEST_EMAIL` and `PLANE_TEST_PASSWORD`

3. Confirm the workspace and credentials are available on the running Plane instance.

## Run

```bash
uv run pytest
uv run pytest -n 3  # in parallel, using 3 workers
uv run pytest tests/test_work_item.py
uv run pytest tests/test_cycle.py tests/test_view.py
uv run pytest tests/test_sprint.py -k board  # sprint activities, in the board layout only
uv run pytest tests/test_view.py -q
uv run pytest tests/test_responsive.py -n 3  # small screens
uv run pytest tests/test_responsive.py -k phone  # one screen only
uv run pytest -k 'not phone and not tablet'  # default width (1280) only
```

To check whether a test is flaky, repeat it with `--count`. Add `-x` to stop at the first failure:

```bash
uv run pytest tests/test_view.py --count 5
uv run pytest tests/test_view.py --count 20 -x  # stop at the first failure
```

## Screen sizes

Most tests run at 1280x720. `tests/test_responsive.py` checks the layout on the screens below, and
that key tasks work on the three smaller ones. Each screen gets a different layout from Plane:

| Screen           | Size     | Layout picker | List rows   | Open work item | Calendar work items |
|------------------|----------|---------------|-------------|----------------|---------------------|
| Phone            | 412x839  | Menu of 3     | Stacked     | Full width     | Below the calendar  |
| Tablet portrait  | 768x1024 | Menu of 5     | Stacked     | Half width     | In day cells        |
| Tablet landscape | 1024x768 | Menu of 5     | Single line | Half width     | In day cells        |
| Desktop          | 1280x720 | 5 tabs        | Single line | Half width     | In day cells        |

* Phones narrower than 412 pixels, such as the iPhone SE, are unsupported. This is a choice made
  for this suite. Plane sets no such limit.
* Other widths, such as 540, mostly repeat one of these layouts. Plane's layout changes at 640, 768,
  1024 and 1280 pixels, and the layout picker also depends on whether the sidebar is open.
* The screens and their expected layouts are in
  [screens.py](src/plane_ui_tests/screens.py).

Plane v1.5.3 has three bugs on these screens. Their tests are marked as expected failures, and will
be reported as failed once Plane fixes them, as a reminder to remove the mark:

* Phone: the sidebar covers the page on the first visit. Plane tries to collapse it but does not.
  Reported as [#9356](https://github.com/makeplane/plane/issues/9356).
* Tablet portrait: with the sidebar open, "Add work item", "Analytics" and "Add view" are cut off at
  the right edge. Not reported yet; see the [draft report](bugreports/buttons-at-768.md).
* Tablet portrait: the user's avatar, which opens their settings, is cut off at the right edge. With
  a very short workspace name it fits, and the test is then reported as failed. Reported as
  [#11056](https://github.com/makeplane/plane/issues/11056).

On a phone, Plane also opens a board card as a full page instead of a panel, and does not let you
open a work item from the calendar. The tests do not cover either.

## When a test fails

* `heal-evidence/` has the error, accessibility snapshot, DOM and screenshot. It is kept until the
  same test fails again.
* For a Playwright trace, rerun the failed test with `--tracing retain-on-failure`. It is saved in
  `test-results/` until the next run. Tracing is off by default because it slows parallel runs.

To diagnose the failure and repair the page objects, run `/heal-tests` in Claude Code. See
[Self-healing tests](docs/self-healing.md).

## Test isolation

* Project fixtures create a unique project through the API.
* Project cleanup deletes the project and dependent test objects.
* Tests use unique names and API-created prerequisites.
* The suite signs in once, even with parallel workers, and gives each test a fresh browser context
  with that session.
* Stable date helpers choose dates relative to today, avoiding fixed past/future boundaries.
* Sprint tests use due dates on weekdays in the middle of next month. The calendar layout hides
  weekends, and the current month may have no later date to move a work item to.
* The work items layout and grouping are saved per project, so changing them in a test's own project
  does not affect other tests.
* Tests do not depend on execution order.

Some tests must not use the shared session or user:

* Tests that sign out: use the `page` fixture and call `sign_in()`, because signing out ends the
  shared session for every other test.
* Tests that change the account (email, password, deactivation) or preferences (theme, sidebar): use
  a separate Plane user, because this state is stored per user. Mark tests that share that user with
  `@pytest.mark.xdist_group('account')` so they run one at a time on the same worker.

For a full regression reset, stop and recreate the Plane Docker environment from
`plane-app/docker-compose.yaml`, then run the suite against a freshly initialized workspace.

## Current environment limitations

The installed Plane `v1.5.3` UI in this workspace exposes only one assignable project member.
The work item test therefore covers a single assignee; testing multiple assignees requires an
environment with at least two assignable users. Cycle descriptions and view descriptions are
also not editable in the tested UI version; the cycle test verifies description persistence by
API update after UI creation.
