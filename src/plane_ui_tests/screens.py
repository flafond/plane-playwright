"""Screens that the responsive tests cover, and the layout Plane should show on each.

Plane changes its layout at 640, 768, 1024 and 1280 pixels. Each screen here gets a different
layout. Phones narrower than 412 pixels are unsupported.
"""

from dataclasses import dataclass
from typing import Any

# Plane looks for a mobile browser separately from the screen's width.
PHONE_USER_AGENT = (
    'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/161.0.0.0 Mobile Safari/537.36'
)
ALL_LAYOUTS = ('List', 'Board', 'Calendar', 'Table', 'Timeline')
PHONE_LAYOUTS = ('List', 'Board', 'Calendar')


@dataclass(frozen=True)
class Screen:
    """A screen size and the layout expected on it.

    Attributes:
        name: Short name, used in test IDs.
        width: Viewport width in pixels.
        height: Viewport height in pixels.
        is_phone: Whether to emulate touch and a mobile browser.
        sidebar_docked: Whether the sidebar starts open beside the content.
        crowded_by_sidebar: Whether an open sidebar covers or pushes out some controls, so that a
            user has to collapse it first.
        has_layout_tabs: Whether layouts are chosen with tabs instead of a menu.
        layouts: Names of the layouts offered, in order.
        single_line_rows: Whether a list row shows its properties beside the title, not below it.
        panel_share: Share of the content's width that an open work item takes up.
    """

    name: str
    width: int
    height: int
    is_phone: bool = False
    sidebar_docked: bool = True
    crowded_by_sidebar: bool = False
    has_layout_tabs: bool = False
    layouts: tuple[str, ...] = ALL_LAYOUTS
    single_line_rows: bool = True
    panel_share: float = 0.5

    def context_args(self) -> dict[str, Any]:
        """Return the Playwright browser context arguments that emulate this screen."""
        args: dict[str, Any] = {'viewport': {'width': self.width, 'height': self.height}}
        if self.is_phone:
            args |= {
                'is_mobile': True,
                'has_touch': True,
                'device_scale_factor': 2.625,
                'user_agent': PHONE_USER_AGENT,
            }
        return args


PHONE = Screen(
    'phone',
    412,
    839,  # A Pixel 7 is 915 high, less the browser's own toolbars.
    is_phone=True,
    sidebar_docked=False,
    crowded_by_sidebar=True,
    layouts=PHONE_LAYOUTS,
    single_line_rows=False,
    panel_share=1,
)
TABLET_PORTRAIT = Screen(
    'tablet-portrait', 768, 1024, crowded_by_sidebar=True, single_line_rows=False
)
TABLET_LANDSCAPE = Screen('tablet-landscape', 1024, 768)
DESKTOP = Screen('desktop', 1280, 720, has_layout_tabs=True)
