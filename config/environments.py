from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class WebConfig:
    base_url: str
    browser: str = "chrome"       # chrome | firefox | edge
    headless: bool = False
    timeout: int = 10             # seconds — implicit / explicit wait default
    window_size: tuple[int, int] = (1920, 1080)


@dataclass
class ApiConfig:
    base_url: str
    timeout: int = 30             # seconds
    headers: dict = field(default_factory=dict)


@dataclass
class MobileConfig:
    platform: str = "Android"    # Android | iOS
    app_path: str = ""
    device_name: str = ""
    appium_server: str = "http://localhost:4723"


@dataclass
class EnvConfig:
    name: str
    web: WebConfig
    api: ApiConfig
    mobile: MobileConfig = field(default_factory=MobileConfig)


# ── Environment definitions ───────────────────────────────────────────────────

ENVIRONMENTS: dict[str, EnvConfig] = {
    "dev": EnvConfig(
        name="dev",
        web=WebConfig(
            base_url="https://ui.dev.example.com",
            headless=False,
        ),
        api=ApiConfig(
            base_url="https://api.dev.example.com",
        ),
    ),
    "stg": EnvConfig(
        name="stg",
        web=WebConfig(
            base_url="https://stg.example.com",
            headless=True,
        ),
        api=ApiConfig(
            base_url="https://api.stg.example.com",
        ),
    ),
    "prod": EnvConfig(
        name="prod",
        web=WebConfig(
            base_url="https://example.com",
            headless=True,
        ),
        api=ApiConfig(
            base_url="https://api.example.com",
        ),
    ),
}
