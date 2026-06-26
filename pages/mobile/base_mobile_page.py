"""
BaseMobilePage — stub for future Appium / Mobile support.

To activate:
1. Uncomment `Appium-Python-Client` in pyproject.toml
2. Add MobileContext (mirrors BrowserContext) in core/
3. Replace the NotImplementedError stubs below with real implementations

The fluent pattern stays identical to BasePage:
    LoginScreen().enter_username("x").enter_password("y").tap_login()
    → returns HomeScreen()
"""
from __future__ import annotations

import logging

import allure

logger = logging.getLogger(__name__)


class BaseMobilePage:
    """All Mobile screen objects will inherit from this."""

    @property
    def driver(self):
        # Future: return MobileContext.current().driver
        raise NotImplementedError("MobileContext not yet implemented.")

    @staticmethod
    def step(name: str):
        return allure.step(name)

    def attach_screenshot(self, label: str = "screenshot") -> None:
        allure.attach(
            self.driver.get_screenshot_as_png(),
            name=label,
            attachment_type=allure.attachment_type.PNG,
        )
