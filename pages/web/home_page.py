"""
HomePage — sample page demonstrating the dialog return pattern.

Pattern: action that opens a dialog → returns the dialog's Page Object
    HomePage()
        .verify_welcome_message("Admin")
        .click_create_user()       ← returns CreateUserDialog
            .fill_name("Alice")
            .fill_email("alice@example.com")
            .confirm()             ← returns HomePage (dialog closed)
"""

from __future__ import annotations

import logging
from typing import TypeVar


import allure
from selenium.webdriver.common.by import By

from pages.web.base_page import BasePage

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pages.web.login_page import LoginPage

logger = logging.getLogger(__name__)


class _L:
    WELCOME_MSG = (By.TAG_NAME, "werbi-home")
    USER_MENU = (By.ID, "userMenu-button")
    LOGOUT_BTN = (By.XPATH, "//*[@role='menubar']//span[normalize-space()='Logout']")

    @staticmethod
    def NAV_ITEM(label: str) -> tuple:
        return (By.XPATH, f"//rb-teaser-panel-item[h3[text()='{label}']]//a")


T = TypeVar("T", bound=BasePage)


class HomePage(BasePage):
    PATH = "/"

    # ── Assertions ────────────────────────────────────────────────────────────
    @allure.step("Wait for home page loaded")
    def wait_loaded(self, timeout: int = 30) -> HomePage:
        assert self.wait_until_visible(*_L.USER_MENU, timeout=timeout), (
            "User menu not visible after login."
        )
        return self

    @allure.step("Verify home page loaded")
    def verify_loaded(self) -> HomePage:
        assert self.is_visible(*_L.USER_MENU), "User menu not visible — not on home page?"
        return self

    @allure.step("Verify welcome message contains: {expected_name}")
    def verify_welcome_message(self, expected_name: str) -> HomePage:
        text = self.get_text(*_L.WELCOME_MSG)
        assert expected_name in text, f"Expected '{expected_name}' in welcome message, got '{text}'"
        return self

    # ── Navigation actions ────────────────────────────────────────────────────
    @allure.step("Navigate to section: {label}")
    def go_to_section(self, label: str, page: type[T] | None = None) -> HomePage | T:
        self.click(*_L.NAV_ITEM(label))
        return self if page is None else page()

    # ── Logout ────────────────────────────────────────────────────────────────

    @allure.step("Logout")
    def logout(self) -> LoginPage:
        from pages.web.login_page import LoginPage

        self.click(*_L.USER_MENU)
        self.click(*_L.LOGOUT_BTN)
        logger.info("Logged out successfully")
        return LoginPage()


# ── Dialog page objects live near the page that spawns them ──────────────────


class _DL:
    DIALOG = (By.CSS_SELECTOR, "[role='dialog'], .modal")
    NAME_INPUT = (By.CSS_SELECTOR, "[data-testid='user-name']")
    EMAIL_INPUT = (By.CSS_SELECTOR, "[data-testid='user-email']")
    CONFIRM_BTN = (By.CSS_SELECTOR, "[data-testid='confirm']")
    CANCEL_BTN = (By.CSS_SELECTOR, "[data-testid='cancel']")


class CreateUserDialog(BasePage):
    """
    Represents the Create User modal dialog.
    Holds a reference to the parent page so confirm/cancel can return it.
    """

    def __init__(self, parent: HomePage) -> None:
        self._parent = parent

    @allure.step("Verify dialog is open")
    def verify_open(self) -> "CreateUserDialog":
        assert self.is_visible(*_DL.DIALOG), "Create User dialog not visible"
        return self

    @allure.step("Fill name: {name}")
    def fill_name(self, name: str) -> "CreateUserDialog":
        self.type_text(*_DL.NAME_INPUT, name)
        return self

    @allure.step("Fill email: {email}")
    def fill_email(self, email: str) -> "CreateUserDialog":
        self.type_text(*_DL.EMAIL_INPUT, email)
        return self

    @allure.step("Confirm dialog → user created → return to Home")
    def confirm(self) -> HomePage:
        """Submit the dialog — returns parent HomePage."""
        self.click(*_DL.CONFIRM_BTN)
        logger.info("Dialog confirmed, returning to HomePage")
        return self._parent

    @allure.step("Cancel dialog → return to Home")
    def cancel(self) -> HomePage:
        self.click(*_DL.CANCEL_BTN)
        return self._parent
