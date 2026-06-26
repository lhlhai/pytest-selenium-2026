"""
tests/api/test_auth_api.py — sample API tests using the fluent client pattern.

Run:
    uv run pytest tests/api/ -v --env=dev
    uv run pytest tests/api/ -v -n 4 --env=stg
"""
import pytest
import allure


@allure.epic("Authentication")
@allure.feature("Auth API")
class TestAuthApi:

    @allure.story("Successful login")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    @pytest.mark.api
    def test_login_returns_token(self, api):
        """
        POST /auth/login with valid creds → 200 + access_token present.
        Fluent: api.login() returns UserApiClient with token injected.
        """
        user_client = api.login("admin", "password123")
        assert user_client is not None

    @allure.story("User profile")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.api
    def test_get_profile_after_login(self, api):
        """Login → get profile → verify fields present."""
        profile = (
            api
                .login("admin", "password123")
                .get_profile()
        )
        assert "id" in profile
        assert "email" in profile

    @allure.story("User management")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.api
    def test_create_user(self, api):
        """Login → create user → verify response shape."""
        import time
        unique_email = f"test_{int(time.time())}@example.com"

        new_user = (
            api
                .login("admin", "password123")
                .create_user(name="Test User", email=unique_email)
        )

        assert new_user.get("id") is not None
        assert new_user.get("email") == unique_email

    @allure.story("Failed login")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.api
    def test_login_invalid_credentials(self, api):
        """POST /auth/login with wrong creds → 401."""
        api.login_expect_failure(
            username="admin",
            password="wrong_password",
            expected_status=401,
        )

    @allure.story("Failed login")
    @allure.severity(allure.severity_level.NORMAL)
    @pytest.mark.regression
    @pytest.mark.api
    @pytest.mark.parametrize("username,password,expected_status", [
        ("",        "pass",   422),   # missing username → validation error
        ("admin",   "",       422),   # missing password → validation error
        ("unknown", "pass",   401),   # unknown user → unauthorized
    ])
    def test_login_edge_cases(self, api, username, password, expected_status):
        api.login_expect_failure(username, password, expected_status)
