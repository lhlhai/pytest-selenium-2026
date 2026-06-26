"""
LoginPage — sample fluent page object.

Demonstrates the chained behavior pattern:
    LoginPage()
        .navigate()
        .enter_username("admin")
        .enter_password("secret")
        .click_login()          ← returns HomePage on success
                                ← returns LoginPage on failure (wrong creds)
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import TYPE_CHECKING

import allure
from selenium.webdriver.common.by import By

from config.users import User
from pages.web.base_page import BasePage

if TYPE_CHECKING:
    from pages.web.home_page import HomePage

logger = logging.getLogger(__name__)

# ── Locators (keep them in one place per page) ────────────────────────────────


class _L:
    USERNAME = (By.CSS_SELECTOR, "rb-form-input[name=username] input")
    PASSWORD = (By.CSS_SELECTOR, "rb-form-input[name=password] input")
    LOGIN_BTN = (By.CSS_SELECTOR, ".signin-button>button")
    ERROR_MSG = (By.CSS_SELECTOR, ".field-error")
    PAGE_TITLE = (By.CSS_SELECTOR, ".login-header")


class LoginMode(Enum):
    SSO = "/login"
    MANUAL = "/login?sso=false"


class LoginPage(BasePage):
    # ── Navigation ────────────────────────────────────────────────────────────

    @allure.step("Open login page ({mode})")
    def navigate(self, mode: LoginMode = LoginMode.MANUAL) -> LoginPage:
        self.navigate_to(mode.value)
        return self

    # ── Actions ───────────────────────────────────────────────────────────────

    @allure.step("Enter username: {username}")
    def enter_username(self, username: str) -> LoginPage:
        self.type_text(*_L.USERNAME, username)
        return self

    @allure.step("Enter password")
    def enter_password(self, password: str) -> LoginPage:
        self.type_text(*_L.PASSWORD, password)
        return self

    @allure.step("Click login button → expect success")
    def click_login(self) -> HomePage:
        """Click login and return HomePage — call this when expecting success."""
        from pages.web.home_page import HomePage

        self.click(*_L.LOGIN_BTN)
        return HomePage()

    @allure.step("Click login button → expect failure")
    def click_login_expect_failure(self) -> LoginPage:
        """Click login and stay on LoginPage — for negative test cases."""
        self.click(*_L.LOGIN_BTN)
        return self

    # ── Fluent shortcut ───────────────────────────────────────────────────────
    @allure.step("Login as {user}")
    def login(self, user: User) -> HomePage:
        """Full login flow — nhận User object, trả về HomePage."""
        from pages.web.home_page import HomePage

        self.enter_username(user.username)
        self.enter_password(user.password)
        self.click(*_L.LOGIN_BTN)
        logger.info(f"Logged in as: {user}")
        home_page = HomePage()
        home_page.wait_loaded()  # wait for home page to load before returning
        return home_page

    # ── Assertions (return self for chaining) ─────────────────────────────────

    @allure.step("Verify login page is loaded")
    def verify_page_loaded(self) -> LoginPage:
        assert self.is_visible(*_L.PAGE_TITLE), "Login page title not visible"
        return self

    @allure.step("Verify error message is shown")
    def verify_error_shown(self, expected_text: str | None = None) -> LoginPage:
        assert self.is_visible(*_L.ERROR_MSG), "Error message not visible"
        if expected_text:
            actual = self.get_text(*_L.ERROR_MSG)
            assert expected_text in actual, f"Expected '{expected_text}' in '{actual}'"
        self.attach_screenshot("error_state")
        return self
