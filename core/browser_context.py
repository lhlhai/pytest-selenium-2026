"""
BrowserContext — thread-local driver holder.

Each pytest-xdist worker is a separate process, so thread-local storage
gives us an extra safety net when tests spin up thread pools internally.

Usage (managed entirely by the `browser` fixture in conftest.py):
    ctx = BrowserContext(driver, config).bind()
    # ... test runs ...
    ctx.driver.quit()

Page objects call BrowserContext.current() to get the active context
without needing it passed explicitly.
"""
from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import TYPE_CHECKING, Generator

if TYPE_CHECKING:
    from selenium.webdriver.remote.webdriver import WebDriver
    from config.environments import EnvConfig

_local = threading.local()


class BrowserContext:
    def __init__(self, driver: "WebDriver", config: "EnvConfig") -> None:
        self.driver = driver
        self.config = config

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def bind(self) -> "BrowserContext":
        """Attach this context to the current thread. Called by the fixture."""
        _local.ctx = self
        return self

    def unbind(self) -> None:
        """Remove this context from the current thread. Called on teardown."""
        _local.ctx = None

    # ── Access ───────────────────────────────────────────────────────────────

    @staticmethod
    def current() -> "BrowserContext":
        ctx = getattr(_local, "ctx", None)
        if ctx is None:
            raise RuntimeError(
                "No BrowserContext bound to the current thread.\n"
                "Did you forget to include the `browser` fixture in your test?"
            )
        return ctx

    # ── Multi-browser helper (advanced / rare) ───────────────────────────────

    @staticmethod
    @contextmanager
    def use(
        driver: "WebDriver", config: "EnvConfig"
    ) -> Generator["BrowserContext", None, None]:
        """
        Temporarily swap the active context in the current thread.

        Example — test with two browsers simultaneously:
            with BrowserContext.use(driver_b, config) as ctx_b:
                LoginPage().login("user_b", "pass")   # runs on driver_b
            # Back to the original driver automatically
        """
        prev = getattr(_local, "ctx", None)
        new_ctx = BrowserContext(driver, config)
        new_ctx.bind()
        try:
            yield new_ctx
        finally:
            _local.ctx = prev
