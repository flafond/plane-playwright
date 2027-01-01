# [bug]: User menu is pushed off screen by "Star us on GitHub" at tablet widths

**STATUS**: Submitted

[[bug]: User menu is pushed off screen by "Star us on GitHub" at tablet widths](https://github.com/makeplane/plane/issues/11056)

## Current behavior

At viewport widths from 768px to about 815px, the user avatar at the right of the top bar can be
partly or completely cut off. There is no scrollbar or overflow menu to reach it.

The avatar opens the user menu, which leads to personal settings and preferences. The workspace menu
at the top left has workspace settings and "Sign out", but no link to either of those. Searching for
"preferences" in the command palette finds nothing.

This is how much of the avatar is visible:

| Viewport width | "Acme" | "Test Workspace" | "Workspace Redesign 2026" |
|----------------|--------|------------------|---------------------------|
| 767            | 100%   | 100%             | 100%                      |
| 768            | 100%   | 18%              | 0%                        |
| 780            | 100%   | 61%              | 0%                        |
| 800            | 100%   | 100%             | 46%                       |
| 820            | 100%   | 100%             | 100%                      |

The "Star us on GitHub" button seems to be the cause. It is hidden below 768px (`hidden md:flex`) and
does not shrink. Hiding it at 768px makes the avatar fully visible, even with the longest name above.

Collapsing the sidebar does not help. Making the window narrower than 768px does.

## Expected behavior

The user menu is always visible. For example, "Star us on GitHub" could show only its icon, or stay
hidden until there is room for it.

## Steps to reproduce

1. Name the workspace "Workspace Redesign 2026".
2. Set the browser viewport to 768x1024.
3. Open any page in the workspace.
4. Look for the user avatar at the right of the top bar.

## Possibly related

\#9328 reports the top bar overflowing on phones in v1.3.1. This one starts at 768px, and does not
happen just below it.

## Environment

Production

## Browser

Google Chrome (emulated viewport, not a physical tablet)

## Variant

Self-hosted

## Version

v1.5.3 (Community Edition)
