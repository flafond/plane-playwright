# Bug Report

## For Internal use only - not part of submission

Before posting:

1. Plane's form asks you to confirm you've searched existing issues. I only ran a few searches,
   so try these:

   <!-- markdownlint-disable MD013 -->
   ```bash
   gh search issues --repo makeplane/plane --include-prs "header tablet"

   | no issues or pull requests matched your search

   gh search issues --repo makeplane/plane --include-prs "header sidebar"

   | Showing 6 of 6 issues and pull requests
   |
   | KIND   REPO             ID      TITLE                                 LABELS                 UPDATED
   | issue  makeplane/plane  #9255   Workspace name field accepts symb...  bug, plane             about 6 months ago
   | pr     makeplane/plane  #10241  Jira-like all-projects Kanban board                          about 1 month ago
   | pr     makeplane/plane  #8186   regression: sidebar toggle button...  frontend, UI / UX,...  about 1 year ago
   | pr     makeplane/plane  #7200   refactor: Admin App with better l...                         about 1 year ago
   | pr     makeplane/plane  #6959   [WEB-3998] feat: settings page re...  ready to merge         about 1 year ago
   | pr     makeplane/plane  #3111   chore: calendar layout improvement    frontend, improvement  about 3 years ago

   gh search issues --repo makeplane/plane --include-prs "Add work item button"

   | Showing 1 of 1 issues and pull requests
   |
   | KIND  REPO             ID      TITLE                                              LABELS     UPDATED
   | pr    makeplane/plane  #10461  fix(web): fit the project view header on phones               about 29 days ago
   ```
   <!-- markdownlint-enable MD013 -->

   * **#8186** looked plausible, but I confirmed to my satisfaction it's in v1.5.3.
   * **#10461** seems related, but it refers to the ~ 375px range.

   **Status**: No existing issues found

2. Try the steps once in your own Chrome, since I only used an emulated screen. I haven't added the
   GitHub links to the expected-failure notes in the tests. Once you've filed this, send me the
   issue number and I'll add all three together.

   **Status**: Confirmed. See

   ![Screenshot](./plane-768-issues-dark.png)

-- end **"For Internal use only"** --

## Current behavior

On tablet-sized screens with the sidebar open, the buttons on the right of the project page header
run off the edge and are cut off. There is no scrollbar or overflow menu to reach them.

On the Work Items page at 768x1024, "Add work item" is completely hidden and "Analytics" is mostly
hidden. On the Views page, "Add view" is mostly hidden.

A longer project name makes it worse, because the breadcrumb takes space from the buttons. This is
how much of each button is visible with the sidebar at its default 250px:

<!-- markdownlint-disable MD013 -->
| Viewport width | "Add work item", 12-character name | "Add work item", 21-character name | "Add view", 21-character name |
|----------------|------------------------------------|------------------------------------|-------------------------------|
| 768            | 23%                                | 0%                                 | 17%                           |
| 820            | 71%                                | 20%                                | 85%                           |
| 834            | 84%                                | 32%                                | 100%                          |
| 900            | 100%                               | 93%                                | 100%                          |
| 940            | 100%                               | 100%                               | 100%                          |
<!-- markdownlint-enable MD013 -->

Several iPads are 768 to 834px wide in portrait.

Collapsing the sidebar brings the buttons back at 768px.

## Expected behavior

The header buttons stay fully visible at every width where the sidebar is docked. For example, the
breadcrumb could shrink first, or the buttons could switch to icons.

## Steps to reproduce

1. Create a project with a name of about 20 characters, such as "Website Redesign 2026", and add a
   work item.
2. Set the browser viewport to 768x1024, with the sidebar open.
3. Open the project's Work Items page.
4. Look for "Add work item" at the right of the page header.

## Possibly related
<!-- markdownlint-disable MD018 -->
#10279 fixes similar clipping on phones, but its classes are all behind `max-md:`, so they would not
apply at 768px and above.
<!-- markdownlint-enable MD018 -->

## Environment

Production

## Browser

Google Chrome (reproduced in Chromium 161 with an emulated viewport, not on a physical tablet)

## Variant

Self-hosted

## Version

v1.5.3 (Community Edition)
