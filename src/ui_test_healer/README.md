# UI test healer

Saves evidence when a Playwright test fails, so that a person, a Claude Code skill or the Claude API
can work out why and repair the page objects. It never changes a test's outcome.

It needs Python 3.15, pytest, pytest-playwright and git, and knows nothing about the application
under test.

## Add it to a project

1. Load the plugin in the top-level `conftest.py`:

   ```python
   pytest_plugins = ['ui_test_healer.plugin']
   ```

2. Say what may be edited, in `pyproject.toml`:

   ```toml
   [tool.ui-test-healer]
   editable_paths = ["src/app_tests/*.py"]
   protected_paths = ["tests/**"]
   ```

3. Add `heal-evidence/` to `.gitignore`. Evidence contains page content.
4. Copy the `heal-tests` skill to `.claude/skills/`.

## Options

In `[tool.ui-test-healer]`. Paths are glob patterns relative to the project root.

| Option             | Purpose                                                        | Default     |
|--------------------|----------------------------------------------------------------|-------------|
| `editable_paths`   | Files a fix may change                                         | None        |
| `protected_paths`  | Files a fix may never change, even if they are also editable   | None        |
| `app_repo`         | Git URL of the application's source                            | Not set     |
| `app_tag_format`   | How a version becomes a git tag, such as `v{version}`          | `{version}` |
| `app_source_paths` | Folders in that source that affect the UI                      | None        |
| `verified_version` | Last application version the suite passed on                   | Not set     |

In the environment or `.env`:

| Variable              | Purpose                    | Default           |
|-----------------------|----------------------------|-------------------|
| `HEALER_EVIDENCE_DIR` | Where evidence is saved    | `heal-evidence`   |
| `HEALER_API_ENABLED`  | Allow the API command      | `false`           |
| `HEALER_MODEL`        | Model for the API command  | `claude-opus-5-6` |

To record the application's version with each failure, add this hook to `conftest.py`:

```python
def pytest_ui_healer_app_version() -> str:
    return '1.2.3'  # ask the running application
```

## Evidence

Each failed test gets a folder, replaced the next time that test fails:

* `failure.json`: error message, the project's own calls leading to it, versions and URLs
* `aria.yaml`, `dom.html` and `screenshot.png` for each open page; a second page adds `-2`

`dom.html` leaves out icon drawings, scripts and styling, including CSS classes. They are most of a
page's size and rarely help with a locator. The Playwright trace, if enabled, has the full page.

A failure during fixture setup, such as sign-in, saves nothing.

## API command

A skeleton for running in CI, disabled by default:

```bash
python -m ui_test_healer heal-evidence/<test>
```

When enabled, it needs the `anthropic` package and credentials for the Claude API. It sends the
evidence and the page objects involved, checks the answer against `rules.md`, and writes
`proposal.json` next to the evidence. It does not apply the patch, rerun tests, compare application
source or open pull requests.
