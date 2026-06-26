"""
AuthApiClient — sample API client using the fluent pattern.

Mirrors the Web page object style:
    AuthApiClient(config)
        .login("admin", "secret")      ← returns UserApiClient with token
        .get_profile()                 ← returns profile dict
"""
from __future__ import annotations

import logging

import allure
import httpx

from pages.api.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class AuthApiClient(BaseApiClient):
    """Handles /auth endpoints."""

    def __init__(self, base_url: str) -> None:
        super().__init__(base_url)

    @allure.step("API: Login as {username}")
    def login(self, username: str, password: str) -> "UserApiClient":
        """POST /auth/login → returns UserApiClient with auth token injected."""
        response = self.post("/auth/login", json={"username": username, "password": password})
        self.attach_response(response, "login_response")

        assert response.status_code == 200, (
            f"Login failed: {response.status_code} — {response.text}"
        )

        token = response.json().get("access_token")
        assert token, "No access_token in login response"

        logger.info(f"Login successful, token obtained for: {username}")
        return UserApiClient(base_url=self._base_url, token=token)

    @allure.step("API: Login expect failure (status {expected_status})")
    def login_expect_failure(
        self, username: str, password: str, expected_status: int = 401
    ) -> httpx.Response:
        response = self.post("/auth/login", json={"username": username, "password": password})
        self.attach_response(response, "failed_login_response")
        assert response.status_code == expected_status, (
            f"Expected {expected_status}, got {response.status_code}"
        )
        return response


class UserApiClient(BaseApiClient):
    """Handles /users endpoints — requires auth token."""

    def __init__(self, base_url: str, token: str) -> None:
        super().__init__(
            base_url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
        )
        self._token = token

    @allure.step("API: Get current user profile")
    def get_profile(self) -> dict:
        response = self.get("/users/me")
        self.attach_response(response, "profile_response")
        assert response.status_code == 200
        return response.json()

    @allure.step("API: Create user")
    def create_user(self, name: str, email: str) -> dict:
        response = self.post("/users", json={"name": name, "email": email})
        self.attach_response(response, "create_user_response")
        assert response.status_code == 201, f"Create user failed: {response.text}"
        return response.json()

    @allure.step("API: List users")
    def list_users(self, page: int = 1, page_size: int = 20) -> dict:
        response = self.get("/users", params={"page": page, "page_size": page_size})
        self.attach_response(response, "list_users_response")
        assert response.status_code == 200
        return response.json()
