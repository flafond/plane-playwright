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
```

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
