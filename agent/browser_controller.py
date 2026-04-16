from __future__ import annotations

import platform
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


class BrowserController:
    def __init__(
        self,
        *,
        base_url: str,
        screenshots_dir: Path,
        headless: bool = False,
        slow_mo: int = 150,
        max_retries: int = 3,
        typing_delay_ms: int = 75,
    ):
        self.base_url = base_url.rstrip("/") + "/"
        self.screenshots_dir = screenshots_dir
        self.headless = headless
        self.slow_mo = slow_mo
        self.max_retries = max_retries
        self.typing_delay_ms = typing_delay_ms
        self._playwright = None
        self._browser = None
        self._context = None
        self.page = None

    def start(self) -> None:
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
        self._context = self._browser.new_context(viewport={"width": 1440, "height": 960})
        self.page = self._context.new_page()
        self.page.set_default_timeout(5000)

    def stop(self) -> None:
        if self._context is not None:
            self._context.close()
        if self._browser is not None:
            self._browser.close()
        if self._playwright is not None:
            self._playwright.stop()

    def goto(self, path: str) -> None:
        target = path if path.startswith("http") else urljoin(self.base_url, path.lstrip("/"))
        self.retry("navigate", lambda: self.page.goto(target, wait_until="domcontentloaded"))

    def wait_for_heading(self, name: str) -> None:
        self.retry(
            f"wait for heading {name}",
            lambda: self.page.get_by_role("heading", name=name, exact=True).wait_for(),
        )

    def click_button(self, name: str, *, exact: bool = True) -> None:
        self.retry(
            f"click button {name}",
            lambda: self.page.get_by_role("button", name=name, exact=exact).click(),
        )

    def click_link(self, name: str, *, exact: bool = True) -> None:
        self.retry(
            f"click link {name}",
            lambda: self.page.get_by_role("link", name=name, exact=exact).click(),
        )

    def click_first_available_link(self, names: list[str]) -> None:
        for name in names:
            locator = self.page.get_by_role("link", name=name, exact=True)
            if locator.count() > 0:
                self.retry(f"click link {name}", lambda locator=locator: locator.click())
                return
        raise PlaywrightTimeoutError(f"No matching link found for {names}.")

    def fill_field(self, label: str, value: str) -> None:
        def action() -> None:
            locator = self.page.get_by_label(label, exact=True)
            locator.click()
            locator.press(self._select_all_shortcut())
            locator.press("Backspace")
            if value:
                locator.type(value, delay=self.typing_delay_ms)

        self.retry(f"fill field {label}", action)

    def select_option(self, label: str, value: str) -> None:
        self.retry(
            f"select option {value} for {label}",
            lambda: self.page.get_by_label(label, exact=True).select_option(value=value),
        )

    def table_has_cell(self, table_name: str, value: str) -> bool:
        table = self.page.get_by_role("table", name=table_name, exact=True)
        return table.get_by_role("cell", name=value, exact=True).count() > 0

    def status_messages(self) -> list[str]:
        locator = self.page.get_by_role("status")
        if locator.count() == 0:
            return []
        return [message.strip() for message in locator.all_inner_texts() if message.strip()]

    def take_screenshot(self, filename: str) -> str:
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        path = self.screenshots_dir / filename
        self.page.screenshot(path=str(path), full_page=True)
        return str(path)

    def retry(self, action_name: str, operation: Callable[[], object]) -> object:
        last_error: Exception | None = None
        for _attempt in range(1, self.max_retries + 1):
            try:
                return operation()
            except (PlaywrightTimeoutError, PlaywrightError) as exc:
                last_error = exc
                self.page.wait_for_timeout(250)
        raise RuntimeError(f"Browser action failed after retries: {action_name}") from last_error

    def _select_all_shortcut(self) -> str:
        return "Meta+A" if platform.system() == "Darwin" else "Control+A"
