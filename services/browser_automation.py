from __future__ import annotations

from typing import Any


class PlaywrightAutomation:
    """
    Optional browser automation scaffold.

    Install extras manually when needed:
      pip install playwright
      playwright install
    """

    def login_and_collect(self, url: str, selectors: dict[str, str]) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "Playwright scaffold only. Implement site-specific login and extraction flow."
        )
