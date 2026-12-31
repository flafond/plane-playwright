# Self-healing tests

A Plane upgrade can break these tests by renaming an element or by changing how something is done.
Self-healing here means help with the repair. A broken test still fails, and a person reviews the
fix.

## How it works

1. A test fails, and the `ui_test_healer` plugin saves evidence in `heal-evidence/`.
2. In Claude Code, run `/heal-tests`. It diagnoses the failure using the evidence and, after an
   upgrade, the difference between the two versions of Plane's source.
3. If Plane changed on purpose, or the page objects are wrong, it edits the page objects and reruns
   the tests.
4. You review the uncommitted diff, then commit or discard it.

The labels and limits are in [rules.md](../src/ui_test_healer/rules.md).

## Why it works this way

* **No fallback locators during a run.** A looser locator can match the wrong element and hide a
  real regression. One rename also tends to break several locators for the same element.
* **Fixes touch page objects, never tests.** Page objects say how to do something. Tests say what
  must be true, so they still catch a bug that the healer would otherwise adapt to.
* **Process changes need a citation.** A release note or commit must show the change was intended.
* **No confidence score.** A fix is judged by whether the locator is unique and the tests pass.

## Limits

* It repairs what broke. It does not predict breakage before an upgrade.
* A change that breaks no test goes unnoticed, unless the source comparison happens to show it.
* Sign-in failures save no evidence, because they happen during fixture setup.
* Evidence and traces include page content and session data. Do not share them publicly.

## The healer is a separate package

`src/ui_test_healer/` knows nothing about Plane, and a test enforces that. Plane's details are in:

* `[tool.ui-test-healer]` in `pyproject.toml`
* `pytest_ui_healer_app_version` in `tests/conftest.py`

To move it to its own project:

1. Move `src/ui_test_healer/` and `tests/ui_test_healer/`.
2. Register the plugin as a `pytest11` entry point, so projects need not load it themselves.
3. Distribute the skill, for example as a Claude Code plugin.

It is worth waiting for a second project, which will show what the two really have in common.
[Its README](../src/ui_test_healer/README.md) explains how to add it to a project.

## Possible next steps

* Finish the API command so it can run in CI.
* Report which page objects an upgrade is likely to break before installing it.
