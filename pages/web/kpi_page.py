from __future__ import annotations

from enum import Enum
import logging

import allure
import pytest_check as check
from selenium.webdriver.common.by import By

from pages.web.base_page import BasePage

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pages.web.login_page import LoginPage

logger = logging.getLogger(__name__)


# ── Enums ─────────────────────────────────────────────────────────────────────


class MonthlyChart(Enum):
    IWE = "IWE, IWE YTM Plan and others per Calendar month"
    ER = "Efficiency Rate, ER YTM per Calendar month"
    VTR = "VT Reduction, VTR YTM per Calendar month"


class ViewMode(Enum):
    CHART = "chart"
    TABLE = "table"
    DRILLDOWN = "drilldown"


class PeriodMode(Enum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"
    DAILY = "daily"


# ── Locators ──────────────────────────────────────────────────────────────────


class _L:
    # Page root
    KPI_MONTHLY_PAGE = (By.TAG_NAME, "app-kpi-monthly-page")

    # Controls wrapper
    CONTROLS_WRAPPER = (By.CSS_SELECTOR, ".kpi-controls-wrapper")
    COLLAPSE_BTN = (By.CSS_SELECTOR, ".collapse-icon-btn")
    FILTER_OPEN_BTN = (By.CSS_SELECTOR, ".filter-funnel-btn[aria-label='Open filter selection']")
    FILTER_CLEAR_BTN = (By.CSS_SELECTOR, ".filter-funnel-btn[aria-label='Clear filters']")

    # Filters row
    FILTERS_ROW = (By.CSS_SELECTOR, ".kpi-row--filters")

    # Context selector dialog
    FILTER_DIALOG = (By.TAG_NAME, "werbi-context-selector-dialog")

    @staticmethod
    def KPI_MONTHLY_CHART(name: MonthlyChart) -> tuple:
        return (
            By.XPATH,
            f"//div[@class='chart-card-header']"
            f"[h3[normalize-space()='{name.value}']]"
            f"//following::app-werbi-combo-chart[1]",
        )

    @staticmethod
    def RADIO(group_name: str, value: str) -> tuple:
        """Radio input by name + value attribute."""
        return (
            By.CSS_SELECTOR,
            f"input[type='radio'][name='{group_name}'][value='{value}']",
        )

    @staticmethod
    def DROPDOWN_IN_CTRL(label: str) -> tuple:
        """dropdown-filter bên trong ctrl có ctrl-label khớp."""
        return (
            By.XPATH,
            f"//div[contains(@class,'ctrl')]"
            f"[.//div[@class='ctrl-label'][normalize-space()='{label}']]"
            f"//dropdown-filter",
        )


# ── Page Object ───────────────────────────────────────────────────────────────


class KPIPage(BasePage):
    PATH = "/kpis/kpi"

    # ── Assertions ────────────────────────────────────────────────────────────

    @allure.step("Verify KPI page loaded")
    def verify_loaded(self) -> KPIPage:
        assert self.wait_until_visible(*_L.KPI_MONTHLY_PAGE), "KPI monthly page not visible"
        return self

    @allure.step("Verify KPI monthly chart loaded: {chart_name.value}")
    def verify_kpi_monthly_chart_loaded(self, chart_name: MonthlyChart) -> KPIPage:
        check.is_true(
            self.is_visible(*_L.KPI_MONTHLY_CHART(chart_name)),
            f"KPI monthly chart '{chart_name.value}' not visible.",
        )
        return self

    @allure.step("Verify filters row is visible")
    def verify_filters_expanded(self) -> KPIPage:
        assert self.is_visible(*_L.FILTERS_ROW), "Filters row is collapsed"
        return self

    @allure.step("Verify filters row is hidden")
    def verify_filters_collapsed(self) -> KPIPage:
        assert not self.is_visible(*_L.FILTERS_ROW, timeout=2), "Filters row should be hidden"
        return self

    # ── Analysis Layout ───────────────────────────────────────────────────────

    @allure.step("Select view mode: {mode.value}")
    def select_view_mode(self, mode: ViewMode) -> KPIPage:
        self.click(*_L.RADIO("viewMode", mode.value))
        logger.info(f"View mode changed to: {mode.value}")
        return self

    # ── Period of Time ────────────────────────────────────────────────────────

    @allure.step("Select period mode: {mode.value}")
    def select_period_mode(self, mode: PeriodMode) -> KPIPage:
        self.click(*_L.RADIO("periodMode", mode.value))
        logger.info(f"Period mode changed to: {mode.value}")
        return self

    # ── Year dropdown ─────────────────────────────────────────────────────────

    @allure.step("Select year: {year}")
    def select_year(self, year: str) -> KPIPage:
        self.select_dropdown_option(
            *_L.DROPDOWN_IN_CTRL("Year:"),
            option_text=year,
        )
        return self

    # ── Date Range (Daily only) ───────────────────────────────────────────────

    @allure.step("Select date range: {from_date} → {to_date}")
    def select_date_range(self, *, from_date: str, to_date: str) -> KPIPage:
        """Chỉ visible khi period=daily."""
        self.select_dropdown_option(
            By.CSS_SELECTOR,
            "dropdown-filter[placeholder='From']",
            option_text=from_date,
        )
        self.select_dropdown_option(
            By.CSS_SELECTOR,
            "dropdown-filter[placeholder='To']",
            option_text=to_date,
        )
        return self

    # ── Filter row buttons ────────────────────────────────────────────────────

    @allure.step("Click collapse toggle")
    def toggle_collapse(self) -> KPIPage:
        self.click(*_L.COLLAPSE_BTN)
        return self

    @allure.step("Clear all filters")
    def clear_filters(self) -> KPIPage:
        self.click(*_L.FILTER_CLEAR_BTN)
        logger.info("All filters cleared")
        return self

    @allure.step("Open filter selection dialog")
    def open_filter_dialog(self) -> KPIFilterDialog:
        self.click(*_L.FILTER_OPEN_BTN)
        return KPIFilterDialog(parent=self)

    # ── Filter dropdowns ──────────────────────────────────────────────────────

    @allure.step("Select GB: {values}")
    def select_gb(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("GB", *values)
        return self

    @allure.step("Select PG: {values}")
    def select_pg(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("PG", *values)
        return self

    @allure.step("Select RB Plant: {values}")
    def select_rb_plant(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("RB Plant", *values)
        return self

    @allure.step("Select SAP Plant: {values}")
    def select_sap_plant(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("SAP Plant", *values)
        return self

    @allure.step("Select Level 1: {values}")
    def select_level1(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("Level 1", *values)
        return self

    @allure.step("Select Level 2: {values}")
    def select_level2(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("Level 2", *values)
        return self

    @allure.step("Select Level 3: {values}")
    def select_level3(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("Level 3", *values)
        return self

    @allure.step("Select Cost Center: {values}")
    def select_cost_center(self, *values: str) -> KPIPage:
        self._select_multi_dropdown("Cost Center", *values)
        return self

    # ── Private helpers ───────────────────────────────────────────────────────

    def _select_multi_dropdown(self, label: str, *values: str) -> None:
        """Click từng option trong multi-select dropdown theo ctrl-label."""
        for value in values:
            self.select_dropdown_option(
                *_L.DROPDOWN_IN_CTRL(label),
                option_text=value,
            )
            logger.debug(f"Selected '{value}' in '{label}' dropdown")


# ── Filter Dialog ─────────────────────────────────────────────────────────────


class _DL:
    DIALOG = (By.TAG_NAME, "werbi-context-selector-dialog")
    CONFIRM_BTN = (By.CSS_SELECTOR, "werbi-context-selector-dialog [data-testid='confirm']")
    CLEAR_BTN = (By.CSS_SELECTOR, "werbi-context-selector-dialog [data-testid='clear']")
    CANCEL_BTN = (By.CSS_SELECTOR, "werbi-context-selector-dialog [data-testid='cancel']")


class KPIFilterDialog(BasePage):
    """
    werbi-context-selector-dialog — mở từ KPIPage.open_filter_dialog()
    Confirm → trả về KPIPage
    """

    def __init__(self, parent: KPIPage) -> None:
        self._parent = parent

    @allure.step("Verify filter dialog open")
    def verify_open(self) -> KPIFilterDialog:
        assert self.is_visible(*_DL.DIALOG), "Filter selection dialog not visible"
        return self

    @allure.step("Confirm filter selection")
    def confirm(self) -> KPIPage:
        self.click(*_DL.CONFIRM_BTN)
        return self._parent

    @allure.step("Clear filter selection")
    def clear(self) -> KPIFilterDialog:
        self.click(*_DL.CLEAR_BTN)
        return self

    @allure.step("Cancel filter dialog")
    def cancel(self) -> KPIPage:
        self.click(*_DL.CANCEL_BTN)
        return self._parent
