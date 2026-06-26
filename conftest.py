"""
conftest.py — pytest fixtures, CLI options, and global hooks.

Fixture hierarchy:
    env_config  (session)     ← parsed from CLI --env / --browser
    users       (session)     ← parsed from --user args or --users-file
        └── browser (function) ← creates driver, binds BrowserContext
        └── api     (function) ← creates httpx client

User fixtures (filter by role):
    user    ← parametrized — mỗi test chạy với từng user
    admin   ← first user có role="admin"
    manager ← first user có role="manager"
    viewer  ← first user có role="viewer"

Allure integration:
    - environment.properties written once per session
    - screenshot + page source auto-attached on test failure
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Generator

import allure
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager

from config.environments import ENVIRONMENTS, EnvConfig
from config.users import User, UserRegistry
from core.browser_context import BrowserContext

logger = logging.getLogger(__name__)

# ── CLI options ───────────────────────────────────────────────────────────────


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        default="dev",
        choices=list(ENVIRONMENTS.keys()),
        help="Target environment (dev | stg | prod)",
    )
    parser.addoption(
        "--browser",
        default=None,
        choices=["chrome", "firefox", "edge"],
        help="Browser override (default: from environment config)",
    )
    parser.addoption(
        "--headless",
        action="store_true",
        default=None,
        help="Force headless mode",
    )
    parser.addoption(
        "--user",
        action="append",
        default=[],
        metavar="username:password[:role]",
        help=(
            "User credentials. Dùng nhiều lần cho nhiều users.\n"
            "Example: --user=admin:secret:admin --user=viewer:pass:viewer"
        ),
    )
    parser.addoption(
        "--users-file",
        default=None,
        metavar="PATH",
        help=(
            "JSON file chứa credentials. Bị override nếu có --user.\n"
            "Example: --users-file=config/users/stg_users.json"
        ),
    )


# ── Session-scoped config ─────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def env_config(request) -> EnvConfig:
    env_name = request.config.getoption("--env")
    browser_override = request.config.getoption("--browser")
    headless_override = request.config.getoption("--headless")

    config = ENVIRONMENTS[env_name]

    if browser_override:
        config.web.browser = browser_override
    if headless_override is not None:
        config.web.headless = headless_override

    logger.info(
        f"Environment: {env_name} | Browser: {config.web.browser} | Headless: {config.web.headless}"
    )
    return config


@pytest.fixture(scope="session")
def users(request) -> UserRegistry:
    """
    Load users theo priority:
    1. --user CLI args  (nếu có)
    2. --users-file     (nếu có)
    3. Empty registry   (tests dùng `user` fixture sẽ bị skip)
    """
    cli_users = request.config.getoption("--user")
    users_file = request.config.getoption("--users-file")

    if cli_users:
        registry = UserRegistry.from_cli(cli_users)
        logger.info(f"Users loaded from CLI: {registry}")
        return registry

    if users_file:
        registry = UserRegistry.from_file(users_file)
        logger.info(f"Users loaded from file '{users_file}': {registry}")
        return registry

    logger.warning("No users provided. Use --user=u:p:role or --users-file=path.json")
    return UserRegistry([])


@pytest.fixture(scope="session", autouse=True)
def allure_environment(env_config: EnvConfig) -> None:
    """Write environment.properties cho Allure overview page."""
    results_dir = Path("reports/allure-results")
    results_dir.mkdir(parents=True, exist_ok=True)

    props = {
        "Environment": env_config.name,
        "Browser": env_config.web.browser,
        "Headless": str(env_config.web.headless),
        "Base URL": env_config.web.base_url,
        "API URL": env_config.api.base_url,
    }

    with open(results_dir / "environment.properties", "w") as f:
        for key, val in props.items():
            f.write(f"{key}={val}\n")


# ── User fixtures (role-based) ────────────────────────────────────────────────


def _get_role_fixture(role: str):
    """Factory tạo fixture lấy first user theo role."""

    @pytest.fixture(scope="function")
    def _fixture(users: UserRegistry) -> User:
        user = users.first_by_role(role)
        if not user:
            pytest.skip(f"No '{role}' user provided. Add --user=u:p:{role}")
        return user

    return _fixture


admin = _get_role_fixture("admin")
manager = _get_role_fixture("manager")
viewer = _get_role_fixture("viewer")


# ── pytest_generate_tests — parametrize `user` từ CLI ────────────────────────


def pytest_generate_tests(metafunc):
    """
    Nếu test nhận fixture `user` → tự động parametrize với tất cả users.

    Mỗi user = 1 test case riêng trong Allure.
    Chạy parallel: mỗi worker nhận 1 test case (1 user).
    """
    if "user" in metafunc.fixturenames:
        raw = metafunc.config.getoption("--user", default=[])
        users_file = metafunc.config.getoption("--users-file", default=None)

        if raw:
            registry = UserRegistry.from_cli(raw)
        elif users_file:
            registry = UserRegistry.from_file(users_file)
        else:
            registry = UserRegistry([])

        all_users = registry.all()

        if not all_users:
            # Không có user → skip thay vì fail
            metafunc.parametrize(
                "user",
                [pytest.param(None, marks=pytest.mark.skip(reason="No users provided"))],
            )
        else:
            metafunc.parametrize(
                "user",
                all_users,
                ids=[u.username for u in all_users],
            )


# ── Web browser fixture ───────────────────────────────────────────────────────


def _create_driver(config: EnvConfig):
    browser = config.web.browser.lower()
    headless = config.web.headless
    w, h = config.web.window_size

    if browser == "chrome":
        opts = ChromeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument(f"--window-size={w},{h}")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        return webdriver.Chrome(
            service=ChromeService(ChromeDriverManager().install()),
            options=opts,
        )

    if browser == "firefox":
        opts = FirefoxOptions()
        if headless:
            opts.add_argument("--headless")
        return webdriver.Firefox(
            service=FirefoxService(GeckoDriverManager().install()),
            options=opts,
        )

    if browser == "edge":
        opts = EdgeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument(f"--window-size={w},{h}")
        return webdriver.Edge(
            service=ChromeService(EdgeChromiumDriverManager().install()),
            options=opts,
        )

    raise ValueError(f"Unsupported browser: {browser}")


@pytest.fixture(scope="function")
def browser(env_config: EnvConfig) -> Generator[BrowserContext, None, None]:
    """
    Fresh browser per test.
    Binds BrowserContext thread-local → page objects tự lấy driver.
    Auto-attach screenshot + page source khi fail (xem hook bên dưới).
    """
    driver = _create_driver(env_config)
    ctx = BrowserContext(driver, env_config).bind()

    yield ctx

    ctx.unbind()
    driver.quit()


# ── API client fixture ────────────────────────────────────────────────────────


@pytest.fixture(scope="function")
def api(env_config: EnvConfig):
    """Unauthenticated AuthApiClient — gọi .login(user) để lấy UserApiClient."""
    from pages.api.auth_client import AuthApiClient

    client = AuthApiClient(base_url=env_config.api.base_url)
    yield client
    client.close()


# ── Auto-attach screenshot on failure ─────────────────────────────────────────


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        try:
            ctx = BrowserContext.current()
            allure.attach(
                ctx.driver.get_screenshot_as_png(),
                name="failure_screenshot",
                attachment_type=allure.attachment_type.PNG,
            )
            allure.attach(
                ctx.driver.page_source,
                name="failure_page_source",
                attachment_type=allure.attachment_type.HTML,
            )
        except RuntimeError:
            pass  # Non-web test — no BrowserContext
