---
name: heal-tests
description: Diagnose a failed Playwright UI test from its saved evidence and, if the application
  changed on purpose or the page objects are wrong, repair the page objects. Use when the user asks
  to heal, repair or diagnose failing UI tests, or after an application upgrade breaks them.
---

# Heal UI tests

Leave a reviewable, uncommitted diff, or an explanation of why there is none. Never commit.

Read `rules.md` in the `ui_test_healer` package (normally `src/ui_test_healer/rules.md`) before
anything else, and follow it throughout. Project details are in `[tool.ui-test-healer]` in
`pyproject.toml`. Run tests the way the project's own instructions say to.

## 1. Check the starting point

* Evidence is in `heal-evidence/<test>/`, or the folder set by `HEALER_EVIDENCE_DIR`. If there is
  none, ask the user to run the failing test, and stop.
* If `git status` shows changes to editable or protected files, stop and say so: your fix could not
  be told apart from the user's work.
* With several failures, compare their evidence first. One change can break many tests.

## 2. Rule out a flaky failure

For **every** run from here on, set `HEALER_EVIDENCE_DIR=heal-evidence/reruns` and pass
`--output heal-evidence/reruns/test-results` to pytest. Otherwise the rerun replaces the original
evidence and deletes any Playwright trace in `test-results/`.

Run no more tests at once than the project's instructions describe. An overloaded server causes
timeouts that look like broken locators.

Rerun the failed test once, unchanged, with `--tracing retain-on-failure`. Tracing slows the
browser, so use it only when running a single test. If the test passes, report
`flaky_or_environment` and stop.

## 3. Diagnose

* Start with `failure.json`: the error, the `frames` leading to it, and `capture_errors`.
* Compare the failed locator with `aria.yaml`, then look at the screenshot. Search `dom.html` only
  for what they do not show, such as attributes or parent elements. It omits icon drawings, scripts
  and CSS classes, so check the trace if a locator depends on those.
* The step that failed may not be the one that broke. Check that the page is in the state the
  earlier steps should have left it in.
* Look for failed requests in the rerun's trace: `trace.zip` holds `.network` files with one JSON
  record per line. A server error points to `app_bug` or `flaky_or_environment`, even when the
  test failed on a missing element.
* If `app_repo` is set and `app_version` differs from `verified_version`, compare the application's
  source. Clone it into a temporary folder outside the project, turn both versions into tags with
  `app_tag_format`, and diff only the relevant files in `app_source_paths`. Look in the commits and
  release notes for the reason.
* If the version has not changed, the application probably has not either. Consider a server
  problem, test data or a mistake in the page object (`test_defect`) before drift.
* Choose a label. If it gets no fix, go to step 6.

## 4. Fix

Make the smallest page object edit. If the test itself would have to change, undo your edits,
explain why, and go to step 6.

## 5. Verify

1. Run the healed test 3 times, one run after another, with `--tracing retain-on-failure`. All 3
   must pass. Simultaneous runs slow the server and can cause timeouts that have nothing to do with
   the fix.
2. Run the full suite once.
3. Check that `git status` lists only editable files as changed.

If verification fails, return to step 3 with the new evidence. After 2 failed fixes, undo your
edits and report `unclear`.

## 6. Report

* The label and the evidence for it, including any citation
* The diff, or why there is no fix
* Every test result, including failures
* For `app_bug`: steps to reproduce, expected result and actual result
* New functions you noticed that no test covers, if you compared the source

If the full suite passed on a newer version, suggest updating `verified_version`. Leave that to the
user.
