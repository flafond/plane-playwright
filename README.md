# Plane Playwright UI Tests

Python/Playwright tests exercise Plane UI flows and verify persisted state through its API.

## Setup

1. Install dependencies and the Chromium browser:

   ```bash
   uv sync
   uv run playwright install chromium
   ```

2. Copy `.env.example` to `.env` and set:
   - `PLANE_BASE_URL`
   - `PLANE_WORKSPACE_SLUG`
   - a personal access token in `PLANE_API_KEY`
   - credentials for a workspace administrator in `PLANE_TEST_EMAIL` and `PLANE_TEST_PASSWORD`

3. Confirm the workspace and credentials are available on the running Plane instance.

## Run

```bash
uv run pytest
uv run pytest tests/test_work_item.py
uv run pytest tests/test_cycle.py tests/test_view.py
uv run pytest tests/test_view.py -q
```

Playwright failures include traces and screenshots in `test-results/` when captured by pytest.

## Test isolation

- Project fixtures create a unique project through the API.
- Project cleanup deletes the project and dependent test objects.
- Tests use unique names and API-created prerequisites.
- Stable date helpers choose dates relative to today, avoiding fixed past/future boundaries.
- Tests do not depend on execution order.

For a full regression reset, stop and recreate the Plane Docker environment from
`plane-app/docker-compose.yaml`, then run the suite against a freshly initialized workspace.

## Current environment limitations

The installed Plane `v1.5.3` UI in this workspace exposes only one assignable project member.
The work item test therefore covers a single assignee; testing multiple assignees requires an
environment with at least two assignable users. Cycle descriptions and view descriptions are
also not editable in the tested UI version; the cycle test verifies description persistence by
API update after UI creation.
