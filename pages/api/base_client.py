"""
BaseApiClient — base class for all API client objects.

Mirrors the fluent pattern of BasePage but for HTTP:
- Methods return typed response objects or the next "page" (client state)
- No driver needed; uses httpx.Client from ApiContext (future)
- For now, accepts base_url directly so it works standalone too

Scale path:
    ApiContext (thread-local, like BrowserContext)
        └── BaseApiClient.client → httpx.Client
"""
from __future__ import annotations

import logging
from typing import Any

import allure
import httpx

logger = logging.getLogger(__name__)


class BaseApiClient:
    """All API client objects inherit from this."""

    def __init__(self, base_url: str, headers: dict | None = None, timeout: int = 30) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self._base_url,
            headers=headers or {"Content-Type": "application/json"},
            timeout=timeout,
        )

    def close(self) -> None:
        self._client.close()

    # ── HTTP helpers ─────────────────────────────────────────────────────────

    def get(self, path: str, **kwargs) -> httpx.Response:
        logger.info(f"GET {self._base_url}{path}")
        response = self._client.get(path, **kwargs)
        self._log_response(response)
        return response

    def post(self, path: str, json: Any = None, **kwargs) -> httpx.Response:
        logger.info(f"POST {self._base_url}{path} — payload: {json}")
        response = self._client.post(path, json=json, **kwargs)
        self._log_response(response)
        return response

    def put(self, path: str, json: Any = None, **kwargs) -> httpx.Response:
        logger.info(f"PUT {self._base_url}{path}")
        response = self._client.put(path, json=json, **kwargs)
        self._log_response(response)
        return response

    def delete(self, path: str, **kwargs) -> httpx.Response:
        logger.info(f"DELETE {self._base_url}{path}")
        response = self._client.delete(path, **kwargs)
        self._log_response(response)
        return response

    def _log_response(self, response: httpx.Response) -> None:
        logger.info(f"Response: {response.status_code}")
        logger.debug(f"Body: {response.text[:500]}")

    # ── Allure helpers ───────────────────────────────────────────────────────

    @staticmethod
    def step(name: str):
        return allure.step(name)

    def attach_response(self, response: httpx.Response, label: str = "response") -> None:
        allure.attach(
            response.text,
            name=label,
            attachment_type=allure.attachment_type.JSON,
        )
