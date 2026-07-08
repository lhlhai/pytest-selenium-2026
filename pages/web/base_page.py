"""
BasePage — base class for all Web page objects.

Key design decisions:
- Driver is NOT passed in; fetched from thread-local BrowserContext.
- Every public action method is wrapped with @allure.step automatically
  via the `step` staticmethod — keeps page objects readable.
- Screenshot on failure is handled in conftest.py (fixture teardown),
  but pages can also call `self.attach_screenshot(label)` explicitly.

New helper methods added (2026 upgrade):
- Dropdown helpers: select_dropdown_option, select_dropdown_by_text/value/index,
  get_dropdown_options, is_dropdown_option_selected
- Hover & scroll: hover_element, hover_and_click, scroll_to_element,
  scroll_to_top/bottom, scroll_by
- Element state: is_present, is_enabled, is_selected, wait_for_element_disappear
- Enhanced finders: find_all, find_all_visible
- Keyboard: send_keys_to_element, press_enter/tab/escape
- Checkbox/Radio: check_checkbox, uncheck_checkbox, toggle_checkbox, select_radio
- Drag & Drop: drag_and_drop, drag_and_drop_by_offset, click_and_hold_drag,
  double_click, right_click, move_to_element_and_click
- Window/Tab: switch_to_window, switch_to_newest_window, close_current_window,
  maximize_window, set_window_size
- Frame/Alert: switch_to_frame, switch_to_default_content, accept/dismiss_alert,
  get_alert_text, type_in_alert
- Improved click: wait_and_click with retry logic
- Attribute access: get_attribute, get_property
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import allure
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait

from core.browser_context import BrowserContext

if TYPE_CHECKING:
    from selenium.webdriver.remote.webdriver import WebDriver
    from selenium.webdriver.remote.webelement import WebElement
    from config.environments import EnvConfig

logger = logging.getLogger(__name__)


class BasePage:
    """All Web page objects inherit from this."""

    # ── Driver / config access (no constructor args needed) ──────────────────

    @property
    def driver(self) -> "WebDriver":
        return BrowserContext.current().driver

    @property
    def config(self) -> "EnvConfig":
        return BrowserContext.current().config

    @property
    def base_url(self) -> str:
        return BrowserContext.current().config.web.base_url

    @property
    def timeout(self) -> int:
        return BrowserContext.current().config.web.timeout

    # ── Navigation ───────────────────────────────────────────────────────────

    def navigate_to(self, path: str = "") -> "BasePage":
        url = f"{self.base_url}{path}"
        logger.info(f"Navigating to: {url}")
        self.driver.get(url)
        return self

    # ── Wait helpers ─────────────────────────────────────────────────────────

    def wait(self, timeout: int | None = None) -> WebDriverWait:
        return WebDriverWait(self.driver, timeout or self.timeout)

    def find(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.presence_of_element_located((by, value)))

    def find_clickable(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.element_to_be_clickable((by, value)))

    def find_visible(self, by: str, value: str) -> "WebElement":
        return self.wait().until(EC.visibility_of_element_located((by, value)))

    def find_all(self, by: str, value: str) -> list["WebElement"]:
        """Find all elements matching the locator."""
        return self.driver.find_elements(by, value)

    def find_all_visible(self, by: str, value: str) -> list["WebElement"]:
        """Find all visible elements matching the locator."""
        return self.wait().until(EC.presence_of_all_elements_located((by, value)))

    # ── Element state checks ─────────────────────────────────────────────────

    def is_visible(self, by: str, value: str, timeout: int = 3) -> bool:
        """Check if element is visible within timeout."""
        try:
            return self.wait_until_visible(by, value, timeout=timeout)
        except Exception:
            return False

    def is_present(self, by: str, value: str, timeout: int = 3) -> bool:
        """Check if element is present in DOM within timeout."""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except Exception:
            return False

    def is_enabled(self, by: str, value: str, timeout: int = 3) -> bool:
        """Check if element is enabled within timeout."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return el.is_enabled()
        except Exception:
            return False

    def is_selected(self, by: str, value: str, timeout: int = 3) -> bool:
        """Check if element (checkbox/radio) is selected within timeout."""
        try:
            el = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return el.is_selected()
        except Exception:
            return False

    def wait_until_visible(self, by: str, value: str, timeout: int = 30) -> bool:
        """Wait until element is visible."""
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located((by, value)))
            return True
        except Exception:
            return False

    def wait_until_present(self, by: str, value: str, timeout: int = 30) -> bool:
        """Wait until element is present in DOM."""
        try:
            WebDriverWait(self.driver, timeout).until(EC.presence_of_element_located((by, value)))
            return True
        except Exception:
            return False

    def wait_for_element_disappear(
        self, by: str, value: str, timeout: int = 30
    ) -> bool:
        """Wait until element is no longer visible or present in DOM."""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located((by, value))
            )
            return True
        except Exception:
            return False

    # ── Convenience shorthands ───────────────────────────────────────────────

    def click(self, by: str, value: str) -> None:
        logger.debug(f"Clicking: {by}={value}")
        self.find_clickable(by, value).click()

    def wait_and_click(
        self, by: str, value: str, timeout: int = 30, retries: int = 3
    ) -> None:
        """Click with retry logic when element is not immediately clickable."""
        for attempt in range(retries):
            try:
                el = WebDriverWait(self.driver, timeout / retries).until(
                    EC.element_to_be_clickable((by, value))
                )
                self.scroll_to_element(el)
                el.click()
                logger.debug(f"Clicked: {by}={value} (attempt {attempt + 1})")
                return
            except Exception as e:
                if attempt == retries - 1:
                    logger.error(f"Failed to click {by}={value} after {retries} attempts: {e}")
                    raise
                logger.warning(f"Click attempt {attempt + 1} failed, retrying...")

    def type_text(self, by: str, value: str, text: str) -> None:
        logger.debug(f"Typing '{text}' into: {by}={value}")
        el = self.find_clickable(by, value)
        el.clear()
        el.send_keys(text)

    def get_text(self, by: str, value: str) -> str:
        return self.find_visible(by, value).text

    def get_attribute(self, by: str, value: str, attribute: str) -> str | None:
        """Get attribute value of an element."""
        el = self.find(by, value)
        return el.get_attribute(attribute)

    def get_property(self, by: str, value: str, prop: str) -> str | None:
        """Get property value of an element."""
        el = self.find(by, value)
        return el.get_property(prop)

    # ── Dropdown helpers ─────────────────────────────────────────────────────

    def select_dropdown_option(
        self,
        by: str,
        value: str,
        option_text: str | None = None,
        option_value: str | None = None,
        option_index: int | None = None,
    ) -> None:
        """Select an option from a <select> dropdown.

        Args:
            by: Locator strategy (e.g., By.ID, By.CSS_SELECTOR)
            value: Locator value
            option_text: Visible text of the option to select (optional)
            option_value: Value attribute of the option to select (optional)
            option_index: Index of the option to select (optional)

        Priority: option_text > option_value > option_index
        """
        logger.debug(f"Selecting dropdown option: {by}={value}")
        el = self.find_clickable(by, value)
        select = Select(el)

        if option_text is not None:
            select.select_by_visible_text(option_text)
            logger.debug(f"Selected by visible text: '{option_text}'")
        elif option_value is not None:
            select.select_by_value(option_value)
            logger.debug(f"Selected by value: '{option_value}'")
        elif option_index is not None:
            select.select_by_index(option_index)
            logger.debug(f"Selected by index: {option_index}")
        else:
            raise ValueError(
                "Must provide one of: option_text, option_value, or option_index"
            )

    def select_dropdown_by_value(
        self, by: str, value: str, option_value: str
    ) -> None:
        """Convenience method to select dropdown option by value attribute."""
        self.select_dropdown_option(by, value, option_value=option_value)

    def select_dropdown_by_text(
        self, by: str, value: str, option_text: str
    ) -> None:
        """Convenience method to select dropdown option by visible text."""
        self.select_dropdown_option(by, value, option_text=option_text)

    def select_dropdown_by_index(
        self, by: str, value: str, option_index: int
    ) -> None:
        """Convenience method to select dropdown option by index."""
        self.select_dropdown_option(by, value, option_index=option_index)

    def get_dropdown_options(
        self, by: str, value: str
    ) -> list[tuple[str, str, int]]:
        """Get all options from a dropdown as list of (text, value, index)."""
        el = self.find(by, value)
        select = Select(el)
        options = []
        for i, opt in enumerate(select.options):
            options.append((opt.text, opt.get_attribute("value"), i))
        return options

    def is_dropdown_option_selected(
        self, by: str, value: str, option_text: str | None = None
    ) -> bool:
        """Check if a specific option is selected in a dropdown."""
        el = self.find(by, value)
        select = Select(el)
        if option_text:
            return any(opt.text == option_text for opt in select.all_selected_options)
        return len(select.all_selected_options) > 0

    # ── Hover & scroll helpers ───────────────────────────────────────────────

    def hover_element(self, by: str, value: str) -> None:
        """Hover over an element using ActionChains."""
        logger.debug(f"Hovering over: {by}={value}")
        el = self.find_visible(by, value)
        actions = ActionChains(self.driver)
        actions.move_to_element(el).perform()

    def hover_and_click(self, by: str, value: str) -> None:
        """Hover over an element and then click it."""
        logger.debug(f"Hovering and clicking: {by}={value}")
        el = self.find_visible(by, value)
        actions = ActionChains(self.driver)
        actions.move_to_element(el).click().perform()

    def scroll_to_element(self, element: "WebElement") -> None:
        """Scroll page until element is in viewport using JavaScript."""
        self.driver.execute_script(
            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
            element,
        )
        logger.debug("Scrolled to element")

    def scroll_to_element_by_locator(self, by: str, value: str) -> None:
        """Find element by locator and scroll to it."""
        el = self.find(by, value)
        self.scroll_to_element(el)

    def scroll_to_top(self) -> None:
        """Scroll to the top of the page."""
        self.driver.execute_script("window.scrollTo(0, 0);")
        logger.debug("Scrolled to top")

    def scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the page."""
        self.driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight);"
        )
        logger.debug("Scrolled to bottom")

    def scroll_by(self, x: int, y: int) -> None:
        """Scroll by specified x, y offsets."""
        self.driver.execute_script(f"window.scrollBy({x}, {y});")
        logger.debug(f"Scrolled by ({x}, {y})")

    # ── Keyboard helpers ─────────────────────────────────────────────────────

    def send_keys_to_element(
        self, by: str, value: str, keys: str, clear_first: bool = False
    ) -> None:
        """Send keys to an element."""
        el = self.find_clickable(by, value)
        if clear_first:
            el.clear()
        el.send_keys(keys)
        logger.debug(f"Sent keys '{keys}' to: {by}={value}")

    def press_enter(self, by: str, value: str) -> None:
        """Press Enter key on an element."""
        from selenium.webdriver.common.keys import Keys

        self.send_keys_to_element(by, value, Keys.ENTER)

    def press_tab(self, by: str, value: str) -> None:
        """Press Tab key on an element."""
        from selenium.webdriver.common.keys import Keys

        self.send_keys_to_element(by, value, Keys.TAB)

    def press_escape(self, by: str, value: str) -> None:
        """Press Escape key on an element."""
        from selenium.webdriver.common.keys import Keys

        self.send_keys_to_element(by, value, Keys.ESCAPE)

    # ── Checkbox & Radio helpers ─────────────────────────────────────────────

    def check_checkbox(self, by: str, value: str) -> None:
        """Check a checkbox if not already checked."""
        el = self.find_clickable(by, value)
        if not el.is_selected():
            el.click()
            logger.debug(f"Checked: {by}={value}")

    def uncheck_checkbox(self, by: str, value: str) -> None:
        """Uncheck a checkbox if currently checked."""
        el = self.find_clickable(by, value)
        if el.is_selected():
            el.click()
            logger.debug(f"Unchecked: {by}={value}")

    def toggle_checkbox(self, by: str, value: str) -> None:
        """Toggle a checkbox state."""
        el = self.find_clickable(by, value)
        el.click()
        logger.debug(f"Toggled: {by}={value}")

    def select_radio(self, by: str, value: str) -> None:
        """Select a radio button if not already selected."""
        el = self.find_clickable(by, value)
        if not el.is_selected():
            el.click()
            logger.debug(f"Selected radio: {by}={value}")

    # ── Drag & Drop helpers ───────────────────────────────────────────────────

    def drag_and_drop(
        self, source_by: str, source_value: str, target_by: str, target_value: str
    ) -> None:
        """Drag an element and drop it onto another element using ActionChains."""
        logger.debug(f"Dragging from {source_by}={source_value} to {target_by}={target_value}")
        source = self.find_visible(source_by, source_value)
        target = self.find_visible(target_by, target_value)
        actions = ActionChains(self.driver)
        actions.drag_and_drop(source, target).perform()
        logger.debug("Drag and drop completed")

    def drag_and_drop_by_offset(
        self, source_by: str, source_value: str, x_offset: int, y_offset: int
    ) -> None:
        """Drag an element and drop it at a specific offset from its current position."""
        logger.debug(
            f"Dragging {source_by}={source_value} by offset ({x_offset}, {y_offset})"
        )
        source = self.find_visible(source_by, source_value)
        actions = ActionChains(self.driver)
        actions.drag_and_drop_by_offset(source, x_offset, y_offset).perform()
        logger.debug(f"Drag and drop by offset ({x_offset}, {y_offset}) completed")

    def click_and_hold_drag(
        self, source_by: str, source_value: str, target_by: str, target_value: str
    ) -> None:
        """Click and hold source element, move to target, then release."""
        logger.debug(f"Click and hold drag from {source_by}={source_value} to {target_by}={target_value}")
        source = self.find_visible(source_by, source_value)
        target = self.find_visible(target_by, target_value)
        actions = ActionChains(self.driver)
        actions.click_and_hold(source).move_to_element(target).release().perform()
        logger.debug("Click and hold drag completed")

    def double_click(self, by: str, value: str) -> None:
        """Double-click an element using ActionChains."""
        logger.debug(f"Double-clicking: {by}={value}")
        el = self.find_visible(by, value)
        actions = ActionChains(self.driver)
        actions.double_click(el).perform()
        logger.debug("Double-click completed")

    def right_click(self, by: str, value: str) -> None:
        """Right-click (context click) an element using ActionChains."""
        logger.debug(f"Right-clicking: {by}={value}")
        el = self.find_visible(by, value)
        actions = ActionChains(self.driver)
        actions.context_click(el).perform()
        logger.debug("Right-click completed")

    def move_to_element_and_click(
        self, by: str, value: str, x_offset: int = 0, y_offset: int = 0
    ) -> None:
        """Move to element with optional offset and click."""
        logger.debug(f"Moving to {by}={value} with offset ({x_offset}, {y_offset}) and clicking")
        el = self.find_visible(by, value)
        actions = ActionChains(self.driver)
        if x_offset or y_offset:
            actions.move_to_element_with_offset(el, x_offset, y_offset).click().perform()
        else:
            actions.move_to_element(el).click().perform()
        logger.debug("Move and click completed")

    # ── Window & Tab helpers ─────────────────────────────────────────────────

    def switch_to_window(self, window_handle: str) -> None:
        """Switch to a specific window/tab by handle."""
        self.driver.switch_to.window(window_handle)
        logger.debug(f"Switched to window: {window_handle}")

    def switch_to_newest_window(self) -> None:
        """Switch to the most recently opened window/tab."""
        handles = self.driver.window_handles
        self.driver.switch_to.window(handles[-1])
        logger.debug("Switched to newest window")

    def close_current_window(self) -> None:
        """Close the current window/tab."""
        self.driver.close()
        logger.debug("Closed current window")

    def get_window_handles(self) -> list[str]:
        """Get all window handles."""
        return self.driver.window_handles

    def maximize_window(self) -> None:
        """Maximize the browser window."""
        self.driver.maximize_window()
        logger.debug("Maximized window")

    def set_window_size(self, width: int, height: int) -> None:
        """Set browser window size."""
        self.driver.set_window_size(width, height)
        logger.debug(f"Set window size to {width}x{height}")

    # ── Frame & Alert helpers ────────────────────────────────────────────────

    def switch_to_frame(self, frame_ref: str | int | "WebElement") -> None:
        """Switch to a frame by name, index, or WebElement."""
        self.driver.switch_to.frame(frame_ref)
        logger.debug(f"Switched to frame: {frame_ref}")

    def switch_to_default_content(self) -> None:
        """Switch back to the main document from a frame."""
        self.driver.switch_to.default_content()
        logger.debug("Switched to default content")

    def accept_alert(self) -> None:
        """Accept an alert dialog."""
        self.driver.switch_to.alert.accept()
        logger.debug("Accepted alert")

    def dismiss_alert(self) -> None:
        """Dismiss an alert dialog."""
        self.driver.switch_to.alert.dismiss()
        logger.debug("Dismissed alert")

    def get_alert_text(self) -> str:
        """Get the text of an alert dialog."""
        return self.driver.switch_to.alert.text

    def type_in_alert(self, text: str) -> None:
        """Type text into an alert prompt."""
        self.driver.switch_to.alert.send_keys(text)
        logger.debug(f"Typed '{text}' into alert")

    # ── Allure helpers ───────────────────────────────────────────────────────

    @staticmethod
    def step(name: str):
        """Decorator / context manager for allure steps.

        As decorator:
            @BasePage.step("Click submit button")
            def click_submit(self): ...

        As context manager:
            with BasePage.step("Verify toast message"):
                assert ...
        """
        return allure.step(name)

    def attach_screenshot(self, label: str = "screenshot") -> None:
        """Manually attach a screenshot to the current allure step."""
        allure.attach(
            self.driver.get_screenshot_as_png(),
            name=label,
            attachment_type=allure.attachment_type.PNG,
        )

    def attach_page_source(self, label: str = "page_source") -> None:
        allure.attach(
            self.driver.page_source,
            name=label,
            attachment_type=allure.attachment_type.HTML,
        )
