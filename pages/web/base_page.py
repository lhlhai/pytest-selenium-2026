"""
BasePage — base class for all Web page objects.

Key design decisions:
- Driver is NOT passed in; fetched from thread-local BrowserContext.
- Every public action method is wrapped with @allure.step automatically
  via the `step` staticmethod — keeps page objects readable.
- Screenshot on failure is handled in conftest.py (fixture teardown),
  but pages can also call `self.attach_screenshot(label)` explicitly.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import allure
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.browser_context import BrowserContext

if TYPE_CHECKING:
    from selenium.webdriver.remote.webdriver import WebDriver
    from selenium.webdriver.remote.webelement import WebElement
    from config.environments import EnvConfig

logger = logging.getLogger(__name__)


class BasePage:
    """All Web page objects inherit from this."""

    # ── Driver / config access (no constructor args needed) ──────────────────

    @property
    def driver(self) -> "WebDriver":
        return BrowserContext.current().driver

    @property
    def config(self) -> "EnvConfig":
        return BrowserContext.current().config

    @property
    def base_url(self) -> str:
        return BrowserContext.current().config.web.base_url

    @property
    def timeout(self) -> int:
        return BrowserContext.current().config.web.timeout

    # ── Navigation ───────────────────────────────────────────────────────────

    def navigate_to(self, path: str = "") -> "BasePage":
        url = f"{self.base_url}{path}"
        logger.info(f"Navigating to: {url}")
        self.driver.get(url)
        return self

    # ── Wait helpers ─────────────────────────────────────────────────────────

    def wait(self, timeout: int | None = None) -> WebDriverWait:
        return WebDriverWait(self.driver, timeout or self.timeout)

    def find(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.presence_of_element_located((by, value)))

    def find_clickable(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.element_to_be_clickable((by, value)))

    def find_visible(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.visibility_of_element_located((by, value)))

    # ── Convenience shorthands ───────────────────────────────────────────────

    def click(self, by: str, value: str) -> None:
        logger.debug(f"Clicking: {by}={value}")
        self.find_clickable(by, value).click()

    def type_text(self, by: str, value: str, text: str) -> None:
        logger.debug(f"Typing '{text}' into: {by}={value}")
        el = self.find_clickable(by, value)
        el.clear()
        el.send_keys(text)

    def get_text(self, by: str, value: str) -> str:
        return self.find_visible(by, value).text

    def wait_until_visible(self, by: str, value: str, timeout: int = 30) -> bool:
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located((by, value)))
            return True
        except Exception:
            return False

    def is_visible(self, by: str, value: str, timeout: int = 3) -> bool:
        try:
            return self.wait_until_visible(by, value, timeout=timeout)
        except Exception:
            return False

    # ── Allure helpers ───────────────────────────────────────────────────────

    @staticmethod
    def step(name: str):
        """Decorator / context manager for allure steps.

        As decorator:
            @BasePage.step("Click submit button")
            def click_submit(self): ...

        As context manager:
            with BasePage.step("Verify toast message"):
                assert ...
        """
        return allure.step(name)

    def attach_screenshot(self, label: str = "screenshot") -> None:
        """Manually attach a screenshot to the current allure step."""
        allure.attach(
            self.driver.get_screenshot_as_png(),
            name=label,
            attachment_type=allure.attachment_type.PNG,
        )

    def attach_page_source(self, label: str = "page_source") -> None:
        allure.attach(
            self.driver.page_source,
            name=label,
            attachment_type=allure.attachment_type.HTML,
        )
