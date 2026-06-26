"""
tests/web/test_login.py

Fixtures nhận được:
    browser  — fresh Selenium driver per test
    user     — parametrized từ --user CLI args (mỗi user = 1 test case)
    admin    — first user với role="admin"
    viewer   — first user với role="viewer"

Chạy:
    # Tất cả tests với 1 user
    uv run pytest tests/web/ -v --user=admin:secret:admin

    # test_login chạy parallel với 5 users
    uv run pytest tests/web/test_login.py -n 5 \
        --user=u1:p1:admin --user=u2:p2:viewer \
        --user=u3:p3:viewer --user=u4:p4:manager --user=u5:p5:admin

    # Chỉ test admin features
    uv run pytest -k test_admin -v --user=admin:secret:admin
"""

import pytest
import allure

from pages.web.login_page import LoginPage, LoginMode


@allure.epic("Authentication")
@allure.feature("Login")
class TestLogin:
    @allure.story("Successful login — all users")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    @pytest.mark.web
    def test_login_success(self, browser, user):
        """
        Parametrized: chạy với từng user truyền vào CLI.
        Mỗi user = 1 test case riêng trong Allure report.
        """
        login_page = LoginPage()
        home = login_page.navigate().login(user)
        home.verify_loaded()#.verify_welcome_message(user.username)

    @allure.story("Successful login — admin only")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.regression
    @pytest.mark.web
    def test_admin_can_create_user(self, browser, admin):
        """Chỉ chạy với user role=admin."""
        login_page = LoginPage()
        home = login_page.navigate().login(admin)

        home = (
            home.click_create_user()
            .verify_open()
            .fill_name("Alice Nguyen")
            .fill_email("alice@example.com")
            .confirm()
        )
        home.verify_notification("User created successfully")

    @allure.story("Failed login")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.web
    def test_login_wrong_password(self, browser):
        """Negative case — không cần user fixture."""
        login_page = LoginPage()
        (
            login_page.navigate()
            .enter_username("admin")
            .enter_password("wrong_password")
            .click_login_expect_failure()
            .verify_error_shown("Invalid username or password")
        )

    @allure.story("Failed login")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.web
    @pytest.mark.parametrize(
        "username,password,expected_error",
        [
            ("", "pass123", "Username is required"),
            ("admin", "", "Password is required"),
            ("", "", "Username is required"),
        ],
    )
    def test_login_validation(self, browser, username, password, expected_error):
        login_page = LoginPage()
        (
            login_page.navigate()
            .enter_username(username)
            .enter_password(password)
            .click_login_expect_failure()
            .verify_error_shown(expected_error)
        )

    @allure.story("SSO vs Manual login")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.web
    def test_manual_login_form_visible(self, browser):
        """Navigate với mode=MANUAL → form username/password hiện ra."""
        login_page = LoginPage()
        login_page.navigate(LoginMode.MANUAL).verify_page_loaded()

    @allure.story("Session management")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.web
    def test_logout(self, browser, user):
        """Login → logout → verify back on LoginPage."""
        login_page = LoginPage()
        (login_page.navigate().login(user).logout().verify_page_loaded())
